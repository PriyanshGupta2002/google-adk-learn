from google.adk.agents.llm_agent import Agent
from google.adk.tools import load_memory
from google.adk.agents.callback_context import CallbackContext


async def save_to_memory(callback_context: CallbackContext) -> None:
    """Saves the current session to memory."""
    await callback_context.add_session_to_memory()


root_agent = Agent(
    name="memory_agent",
    model="gemini-3.5-flash-lite",
    instruction=(
        "You are the order assistant at CampusX Cafe. "
        "Use what you know from past conversations with the user"
        "such as their preferences and past orders to help them place their order. "
        "Keep replies short."
    ),
    tools=[load_memory],
    after_agent_callback=save_to_memory,
)
