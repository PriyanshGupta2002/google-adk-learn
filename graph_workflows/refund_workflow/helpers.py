import re
import sqlite3

from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

from google.adk.tools import ToolContext

# Uses the database you just created.
DB_PATH = Path(__file__).resolve().parent / "academy.db"

REFUND_WINDOW_DAYS = 7
MAX_COMPLETION_PERCENT = 20


# ---------------------------------------
# Database helpers
# ---------------------------------------


@contextmanager
def database():
    if not DB_PATH.exists():
        raise FileNotFoundError(
            "campusx.db was not found. " "Run setup_database.py first."
        )

    connection = sqlite3.connect(
        DB_PATH,
        timeout=10,
    )

    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")

    try:
        with connection:
            yield connection

    finally:
        connection.close()


def find_enrollment(
    connection,
    enrollment_id,
    student_id,
):
    return connection.execute(
        """
        SELECT
            e.*,
            c.course_name

        FROM enrollments e

        JOIN courses c
            ON e.course_id = c.course_id

        WHERE
            e.enrollment_id = ?
            AND e.student_id = ?
        """,
        (enrollment_id, student_id),
    ).fetchone()


def email_required():
    return {
        "status": "email_required",
        "message": (
            "Please ask the user for the email address "
            "used to purchase their CampusX course."
        ),
    }


def enrollment_not_found():
    return {
        "status": "not_found",
        "message": ("This enrollment was not found " "for the selected student."),
    }


# ---------------------------------------
# Common refund policy
# ---------------------------------------


def evaluate_eligibility(enrollment):
    """Evaluate policy using database facts."""

    purchased_at = datetime.fromisoformat(enrollment["purchased_at"])

    now = datetime.now(timezone.utc)
    age = now - purchased_at

    reasons = []

    if enrollment["status"] != "active":
        reasons.append(f"Enrollment status is already " f"{enrollment['status']}.")

    if age < timedelta(0):
        reasons.append("Purchase date is in the future; review required.")

    elif age > timedelta(days=REFUND_WINDOW_DAYS):
        reasons.append("Purchase is outside the 7-day refund window.")

    if enrollment["completion_percent"] > MAX_COMPLETION_PERCENT:
        reasons.append("Course completion exceeds 20%.")

    eligible = not reasons

    return {
        "enrollment_id": enrollment["enrollment_id"],
        "course_name": enrollment["course_name"],
        "eligible": eligible,
        "reasons": reasons
        or ["Purchase is within 7 days " "and completion is at most 20%."],
        "refund_amount": (enrollment["amount_paid"] if eligible else 0),
        "currency": "INR",
    }


# ---------------------------------------
# Tool 2: Find the student using email
# ---------------------------------------


def identify_student(
    email: str,
) -> dict:
    """Look up a student using their registered email.

    Args:
        email: Email explicitly provided by the user.
    """

    email = email.strip().lower()

    if not re.fullmatch(
        r"[^\s@]+@[^\s@]+\.[^\s@]+",
        email,
    ):
        return {
            "status": "invalid_email",
            "message": ("Please ask the user for a valid email address."),
        }

    with database() as connection:
        student = connection.execute(
            """
            SELECT student_id, name, email

            FROM students

            WHERE email = ? COLLATE NOCASE
            """,
            (email,),
        ).fetchone()

    if student is None:
        return {
            "status": "not_found",
            "message": (
                "No student was found with this email. "
                "Ask the user to check their registered email."
            ),
        }

    return {
        "status": "success",
        "name": student["name"],
        "email": student["email"],
        "student_id": student["student_id"],
    }


# ---------------------------------------
# Tool 3: Get the student's enrollments
# ---------------------------------------


def get_my_enrollments(
    tool_context: ToolContext,
) -> dict:
    """Return enrollments for the student selected by email."""

    student_id = tool_context.state.get("student_id")

    if not student_id:
        return email_required()

    with database() as connection:
        enrollments = connection.execute(
            """
            SELECT
                e.enrollment_id,
                c.course_name,
                e.purchased_at,
                e.amount_paid,
                e.completion_percent,
                e.status

            FROM enrollments e

            JOIN courses c
                ON e.course_id = c.course_id

            WHERE e.student_id = ?

            ORDER BY e.enrollment_id
            """,
            (student_id,),
        ).fetchall()

    return {
        "status": "success",
        "currency": "INR",
        "enrollments": [dict(enrollment) for enrollment in enrollments],
    }


# ---------------------------------------
# Tool 4: Check refund eligibility
# ---------------------------------------


def check_refund_eligibility(enrollment_id: str, student_id: str) -> dict:
    """Check refund eligibility using database records.

    Args:
        enrollment_id: Enrollment ID returned
            by get_my_enrollments.
    """

    if not student_id:
        return email_required()

    with database() as connection:
        enrollment = find_enrollment(
            connection,
            enrollment_id,
            student_id,
        )

        if enrollment is None:
            return enrollment_not_found()

        return {
            "status": "success",
            **evaluate_eligibility(enrollment),
        }


# ---------------------------------------
# Tool 5: Submit a refund request
# ---------------------------------------


def request_refund(
    enrollment_id: str,
    reason: str,
    student_id: str,
) -> dict:
    """Save a refund request after explicit UI confirmation.

    Args:
        enrollment_id: Enrollment ID returned
            by get_my_enrollments.
        reason: The refund reason supplied by the user.
            Never invent a reason.
    """

    if not student_id:
        return email_required()

    reason = reason.strip()

    if not reason:
        return {
            "status": "reason_required",
            "message": "Ask the user for their refund reason.",
        }

    decision = check_refund_eligibility(
        enrollment_id,
        student_id,
    )

    if decision["status"] != "success":
        return decision

    if not decision["eligible"]:
        return {
            **decision,
            "status": "ineligible",
        }

    # ADK supplies the confirmation object.

    with database() as connection:
        # Check and update under one transaction.
        connection.execute("BEGIN IMMEDIATE")

        enrollment = find_enrollment(
            connection,
            enrollment_id,
            student_id,
        )

        if enrollment is None:
            return enrollment_not_found()

        # Recheck in case anything changed
        # while the user was confirming.
        decision = evaluate_eligibility(enrollment)

        if not decision["eligible"]:
            return {
                "status": "ineligible",
                **decision,
            }

        connection.execute(
            """
            UPDATE enrollments

            SET
                status = 'refund_requested',
                refund_reason = ?

            WHERE
                enrollment_id = ?
                AND student_id = ?
                AND status = 'active'
            """,
            (
                reason,
                enrollment_id,
                student_id,
            ),
        )

        return {
            "status": "refund_requested",
            "enrollment_id": enrollment_id,
            "course_name": enrollment["course_name"],
            "refund_amount": enrollment["amount_paid"],
            "currency": "INR",
            "reason": reason,
            "message": ("Demo refund request saved. " "No money has been transferred."),
        }
