# schemas.py — Pydantic models for extraction output and API request/response.
# Stage 1 output is validated against task-specific schemas defined in tasks.py.

from typing import Any

from pydantic import BaseModel, Field


# --- Stage 1 extraction schemas (task-specific) ---
# travel_feasibility extraction output
class TravelExtraction(BaseModel):
    city: str = Field(..., description="Destination city")
    budget: int = Field(..., ge=0, description="Budget in dollars")
    duration_days: int = Field(..., ge=1, le=365, description="Trip duration in days")


# resume_analysis extraction output
class ResumeExtraction(BaseModel):
    skills: list[str] = Field(..., description="List of skills")
    years_experience: int = Field(..., ge=0, description="Years of experience")


# --- API request/response ---
class RunTaskRequest(BaseModel):
    task_name: str = Field(..., description="Name of the task from TASK_REGISTRY")
    user_input: str = Field(..., description="Raw user input for Stage 1 extraction")


class RunTaskResponse(BaseModel):
    structured_data: dict[str, Any] = Field(..., description="Validated JSON from Stage 1")
    final_output: str = Field(..., description="Final text output from Stage 2")


# --- ReAct agent API ---
class RunReactRequest(BaseModel):
    user_input: str = Field(..., description="User input for the ReAct agent")


class RunReactResponse(BaseModel):
    output: str = Field(..., description="Full reasoning trace (Thought, Action, Observation, Final Answer)")
