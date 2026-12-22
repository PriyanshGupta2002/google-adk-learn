from google.adk.agents.llm_agent import Agent
from google.adk.events import Event
from collections.abc import AsyncGenerator
import asyncio


async def get_weather(city: str) -> AsyncGenerator[Event | dict, None]:
    """This tool will be used to tell weather of any city"""
    yield Event(message="(Connecting to weather service...)\n", partial=True)
    await asyncio.sleep(1)
    yield Event(message=f"(Fetching weather for city {city}...)\n", partial=True)
    await asyncio.sleep(1)
    yield {"city": city, "weather": 24, "unit": "celsius", "condition": "sunny"}


def show_callback(callback_context, llm_response):
    if llm_response.partial:
        return None
    print(f"[cb]", end="", flush=True)


root_agent = Agent(
    model="gemini-3.5-flash-lite",
    name="root_agent",
    description="A helpful assistant for user questions.",
    instruction="Answer user questions to the best of your knowledge. You also have access to weather tool so if user asks about weather or temperature of any city you can use it",
    tools=[get_weather],
    after_model_callback=show_callback,
)
