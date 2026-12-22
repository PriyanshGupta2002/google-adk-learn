from google.adk.agents.llm_agent import Agent
from google.adk.events import Event
from google.adk import Workflow
from pydantic import BaseModel
from typing import Literal


class Ticket(BaseModel):
    category: Literal["billing", "technical", "general"]
    query: str


INSTRUCTION = """You are a support ticket classifier. Given a customer ticket, classify it and return ONLY valid JSON, no extra text.

Fields:
- category: one of "billing", "technical", "general"


Rules:
- Base the classification only on the ticket text. Do not invent details.
- Use "urgent" only for outages, security issues, or blocked business-critical work.
- If the ticket is unclear, use category "other" and a low confidence score.
"""

MODEL = "gemini-3.5-flash-lite"

ticket_classifier = Agent(
    model=MODEL,
    name="classifier_agent",
    description="Classifies support tickets by category and priority.",
    instruction=INSTRUCTION,
    output_schema=Ticket,
)


def route_ticket(node_input: Ticket):
    return Event(route=node_input.category, output=node_input)


technical_agent = Agent(
    model=MODEL,
    name="technical_agent",
    description="You are a technical agent",
    input_schema=Ticket,
    instruction="""
You are a helpful technical agent that answers any query related to technical question from campus x students
""",
)


# Node 3B: Billing support
billing_agent = Agent(
    name="billing_agent",
    model=MODEL,
    input_schema=Ticket,
    instruction="""
    You are a CampusX billing support specialist.

    Help the student with their payment or refund issue.
    Ask for relevant transaction details if required.
    Do not invent payment or refund status.
    """,
)


# Node 3C: General support
general_agent = Agent(
    name="general_agent",
    model=MODEL,
    input_schema=Ticket,
    instruction="""
    You are a CampusX general support specialist.

    Help the student with course-related queries.
    Do not invent course details or policies.
    """,
)


# Define the conditional workflow
root_agent = Workflow(
    name="ticket_routing_workflow",
    edges=[
        ("START", ticket_classifier, route_ticket),
        (
            route_ticket,
            {
                "technical": technical_agent,
                "billing": billing_agent,
                "general": general_agent,
            },
        ),
    ],
)
