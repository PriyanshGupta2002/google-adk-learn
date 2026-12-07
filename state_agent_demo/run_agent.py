import asyncio
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(
    BASE_DIR / "state_agent" / ".env"
)  # adk web does this for you; a script must do it itself

from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types
from google.genai.errors import ServerError

from state_agent.agent import root_agent  # <- your existing agent

APP_NAME = "state_agent"
USER_ID = "nitish"

# ---------------------------------------------------------------
# 1. SessionService: where sessions are stored
# ---------------------------------------------------------------
session_service = InMemorySessionService()

# ---------------------------------------------------------------
# 2. Runner: connects the agent to the session service
# ---------------------------------------------------------------
runner = Runner(agent=root_agent, app_name=APP_NAME, session_service=session_service)


# ---------------------------------------------------------------
# 3. Create a session (one conversation)
#    Session services are async, so we wrap the call in asyncio.run()
# ---------------------------------------------------------------
def create_session():
    session = asyncio.run(
        session_service.create_session(
            app_name=APP_NAME,
            user_id=USER_ID,
            state={"student_name": "Priyansh"},  # session id is automatically generated
        )
    )
    print("New session created")
    print(f"  id:          {session.id}")
    print(f"  app_name:    {session.app_name}")
    print(f"  user_id:     {session.user_id}")
    print(f"  events:      {len(session.events)}\n")
    print(
        f"  state at creation:       {session.state}\n"
    )  # <--- shows the session state
    return session


# ---------------------------------------------------------------
# 4. Send one message to a session through the Runner
# ---------------------------------------------------------------
def ask(session_id: str, text: str, state_delta: dict = None):

    print(f"User: {text}")
    message = types.Content(role="user", parts=[types.Part(text=text)])

    try:
        for event in runner.run(
            user_id=USER_ID,
            session_id=session_id,
            new_message=message,
            state_delta=state_delta,
        ):
            if (
                event.is_final_response()
                and event.content is not None
                and event.content.parts
            ):
                text_parts = [
                    part.text
                    for part in event.content.parts
                    if getattr(part, "text", None)
                ]
                if text_parts:
                    print(f"Agent: {' '.join(text_parts)}\n")
    except ServerError as error:
        print(
            "Agent service unavailable (HTTP 503): the model is temporarily "
            "experiencing high demand. Try again later.\n"
        )


def show_session_state(session_id: str):
    session = asyncio.run(
        session_service.get_session(
            app_name=APP_NAME, session_id=session_id, user_id=USER_ID
        )
    )
    print(f"Current session state: {session.state}\n")


# ---------------------------------------------------------------
# Demo
# ---------------------------------------------------------------
print("=== Conversation 1 ===")
chat_1 = create_session()
# ask(chat_1.id, "What is my name?")  # same session -> remembers
# ask(chat_1.id, "I want to take the Gen AI course")  # same session -> remembers
# ask(chat_1.id, "What is the fee for the gen ai course?")  # same session -> remembers

# ask(
#     chat_1.id, "No instead I am interested in web development courses"
# )  # same session -> remembers

# ask(
#     chat_1.id, "What is the fee for the web development course?"
# )  # same session -> remembers

ask(
    chat_1.id, "What is agentic AI?", state_delta={"mode": "beginner"}
)  # same session -> remembers
ask(
    chat_1.id, "What is agentic AI?", state_delta={"mode": "advance"}
)  # same session -> remembers


show_session_state(chat_1.id)
