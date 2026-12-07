from google.adk.agents.llm_agent import Agent
from google.adk.tools import ToolContext

course_fees = {
    "gen ai": 1000,
    "googleadk": 2000,
    "python": 1500,
    "web development": 2500,
    "data science": 3000,
}


def save_course_choice(course_name: str, tool_context: ToolContext) -> dict:
    """
    Save the student's course choice.
    call this tool when the student chooses a course, and it will save the choice in the session state.

    Args:
        course_name: The name of the course chosen by the student.
        tool_context: The context for the tool.

    Returns:
        A dictionary confirming the saved course choice.
    """
    # Here you would implement the logic to save the course choice,
    # e.g., saving to a database or a file. For this example, we'll
    # just return a confirmation message.
    tool_context.state["selected_course"] = course_name.lower().strip()
    # Save the course choice in the tool context state

    return {
        "success": True,
        "message": f"Course choice '{course_name}' has been saved successfully.",
    }


def get_course_fees(tool_context: ToolContext) -> dict:
    """
    Get the fees for a given course.

    Args:
        course_name: The name of the course.
        tool_context: The context for the tool.

    Returns:
        A dictionary containing the fees for the specified course.
    """

    course_name = tool_context.state.get("selected_course")
    if not course_name:
        return {
            "success": False,
            "message": "No course selected. Please select a course first.",
        }
    fees = course_fees.get(course_name.lower().strip())

    if fees is None:
        return {
            "success": False,
            "message": f"Course '{course_name}' not found. Please select a valid course.",
        }
    return {
        "success": True,
        "course_name": course_name,
        "fees_inr": fees,
    }


root_agent = Agent(
    model="gemini-3.5-flash-lite",
    name="root_agent",
    description="A helpful assistant for student questions.",
    instruction="""
You are a campusx assistant now greet the {student_name} and ask them what they want to learn today.
Explain the user's query according to the mode {mode?} provided and provide the answer in a friendly and helpful manner.
Also when the student chooses a course, save the course choice using the save_course_choice tool.
You can also provide the fees for the selected course using the get_course_fees tool the fees is in INR.
""",
    tools=[save_course_choice, get_course_fees],  # Register the tools with the agent
    output_key="final_reply",
)
