from google.adk.agents.llm_agent import Agent
from google.adk import Workflow, Event
from google.adk.workflow import START
from .helpers import identify_student, check_refund_eligibility, request_refund

from pydantic import BaseModel, Field


class StudentInfo(BaseModel):
    email: str = Field(..., description="This will store the email of the user")
    enrollment_id: str = Field(
        ...,
        description="This will store the enrollment id of the student in a particular course for refund",
    )
    refund_reason: str = Field(
        ...,
        description="This will store the refund reason of the student why he wants to refund our course",
    )


MODEL = "gemini-3.5-flash-lite"
student_info_extraction_agent = Agent(
    model=MODEL,
    name="info_classifier",
    output_schema=StudentInfo,
    instruction="""
    You are an intelligent extraction expert you need to extract the student email , enrollment id and refund reason for which he wants the refund if any of 
    those are missing ask the student again to enter the required information. 
""",
)


def recognize_student(node_input: StudentInfo):
    student_info = identify_student(email=node_input.email)
    if student_info["status"] == "invalid_email":
        return Event(message=student_info["message"])
    elif student_info["status"] == "not_found":
        return Event(message=student_info["message"])
    else:
        return Event(
            output=node_input, state={"student_id": student_info["student_id"]}
        )


def check_for_eligibility(node_input: StudentInfo, student_id: str):
    print("node_input", node_input)
    refund_eligibility = check_refund_eligibility(
        enrollment_id=node_input.enrollment_id, student_id=student_id
    )
    if refund_eligibility["status"] == "success":
        return Event(route="process_refund", output=node_input)
    else:
        return Event(message=refund_eligibility["message"])


def process_refund_stage(node_input: StudentInfo, student_id: str):
    request_refund_data = request_refund(
        enrollment_id=node_input.enrollment_id,
        reason=node_input.refund_reason,
        student_id=student_id,
    )
    if request_refund_data["status"] == "refund_requested":
        return Event(
            message="Refund has been successfully raised, you will be refunded shortly"
        )
    else:
        return Event(message=request_refund_data["reasons"])


# Define the conditional workflow
root_agent = Workflow(
    name="process_refund_workflow",
    edges=[
        (
            START,
            student_info_extraction_agent,
            recognize_student,
            check_for_eligibility,
        ),
        (
            check_for_eligibility,
            {
                "process_refund": process_refund_stage,
            },
        ),
    ],
)
