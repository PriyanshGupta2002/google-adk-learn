from google.adk.models import LlmResponse
from google.genai import types


def initialize_student_info(callback_context):
    print(">>>Before Agent Initializing Student")
    state = callback_context.state

    if not state.get("initialized"):
        state["student_name"] = "Rahul"
        state["student_email"] = "rahul@example.com"
        state["ticket_count"] = 0
        state["last_ticket_id"] = None
        state["initialized"] = True

        print(">>>Student State Initialized")

    return None


def inject_user_info_into_llm_request(callback_context, llm_request):
    print(">>>Before model Injecting Personalization ")
    state = callback_context.state
    name = state.get("student_name", "Student")
    email = state.get("student_email", "unknown")

    llm_request.append_instructions([f"Student Name {name}", f"Student Email {email}"])
    return None


def check_authorization(tool, args, tool_context):
    if tool.name == "get_enrollment_status":
        email = args.get("email", "").lower().strip()
        student_email = tool_context.state.get("student_email").lower().strip()

        if student_email != email:
            print(">>> AUTHORIZATION FAILED")

            return {
                "status": "error",
                "message": "You can only access your own enrollment details.",
            }
        print(">>> AUTHORIZATION SUCCESSFUL")
        return None


# -----------------------------
# CHECK CACHE - before tool
# -----------------------------


def check_course_cache(tool, args, tool_context):

    if tool.name == "get_courses":

        cached_courses = tool_context.state.get("cached_courses")

        if cached_courses is not None:

            print(">>> CACHE HIT - SKIPPING TOOL")

            return cached_courses

        print(">>> CACHE MISS")

    return None


# -----------------------------
# SAVE TO CACHE - after tool
# -----------------------------


def save_course_cache(tool, args, tool_context, tool_response):

    if tool.name == "get_courses":

        tool_context.state["cached_courses"] = tool_response

        print(">>> COURSE DATA SAVED TO CACHE")

    return None


def update_ticket_count(tool, args, tool_context, tool_response):
    if tool.name == "create_support_ticket":

        if tool_response.get("status") == "success":
            count = tool_context.state.get("ticket_count", 0)
            ticket_id = tool_response.get("ticket_id")
            tool_context.state["ticket_count"] = count + 1
            tool_context.state["last_ticket_id"] = ticket_id
            print(">>>Ticket Count Updated Successfully")

    return None


def check_ticket_creation_status(tool, args, tool_context):
    if tool.name == "create_support_ticket":
        ticket_count = tool_context.state.get("ticket_count", 0)
        if ticket_count == 1:
            print(">>>Ticket Creation Limit Reached")
            return {
                "status": "error",
                "message": "A user can cannot create more than one support ticket in the current conversation",
            }
        print(">>>Ticket Created Successfully")
    return None


def check_competitor_guardrail(callback_context, llm_request):

    print(">>> CHECKING COMPETITOR GUARDRAIL")

    # Get the latest message
    user_message = llm_request.contents[-1].parts[0].text or ""

    # List of competitors
    competitors = ["andrew ng", "byjus"]

    # Check for competitor names
    if any(name in user_message.lower() for name in competitors):

        print(">>> GUARDRAIL TRIGGERED")

        return LlmResponse(
            content=types.Content(
                role="model",
                parts=[
                    types.Part(
                        text="I can only help with CampusX courses and student support."
                    )
                ],
            )
        )

    print(">>> GUARDRAIL PASSED")

    return None
