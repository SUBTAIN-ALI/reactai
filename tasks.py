# tasks.py — Generic Task definition and TASK_REGISTRY.
# Agent reads task config; no hardcoded task logic in agent.

from typing import Any, Type

from pydantic import BaseModel

from schemas import ResumeExtraction, TravelExtraction
from tools import OPENAI_TOOL_DEFINITIONS


class Task:
    """Single task: extraction prompt, processing prompt, schema, and allowed tools."""

    def __init__(
        self,
        name: str,
        extraction_prompt: str,
        processing_prompt: str,
        schema: Type[BaseModel],
        tools: list[dict[str, Any]] | None = None,
    ):
        self.name = name
        self.extraction_prompt = extraction_prompt
        self.processing_prompt = processing_prompt
        self.schema = schema
        # Only tools in this list are sent to Stage 2; no arbitrary tool names.
        self.tools = tools or []


# Tool subset for travel_feasibility (only these three).
TRAVEL_TOOLS = [
    defn for defn in OPENAI_TOOL_DEFINITIONS
    if defn["function"]["name"] in ("get_flight_cost", "get_hotel_cost", "get_food_cost")
]

TASK_REGISTRY: dict[str, Task] = {
    "travel_feasibility": Task(
        name="travel_feasibility",
        extraction_prompt="""You extract travel planning details from the user's message.
Output valid JSON only, with exactly these keys: "city", "budget", "duration_days".
- city: string, the destination city.
- budget: integer, total budget in USD.
- duration_days: integer, length of trip in days.
Return ONLY valid JSON. No explanations.""",
        processing_prompt="""You are a travel feasibility assistant. You will receive structured data: city, budget, duration_days.
You MUST use the provided tools to get flight cost, hotel cost, and food cost. Do NOT invent or guess costs.
Call get_flight_cost(city), get_hotel_cost(city, duration_days), and get_food_cost(duration_days).
Then compare total cost to budget and state whether the trip is feasible and a brief summary.
Base your answer only on tool results.""",
        schema=TravelExtraction,
        tools=TRAVEL_TOOLS,
    ),
    "resume_analysis": Task(
        name="resume_analysis",
        extraction_prompt="""You extract candidate information from the user's message.
Output valid JSON only, with exactly these keys: "skills", "years_experience".
- skills: list of strings, each skill mentioned.
- years_experience: integer.
Return ONLY valid JSON. No explanations.""",
        processing_prompt="""You are a resume analyst. You will receive structured data: skills (list) and years_experience.
Evaluate the candidate's strength based only on this data. Provide a short assessment (no tools).""",
        schema=ResumeExtraction,
        tools=[],  # No tools for this task.
    ),
}
