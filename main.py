# main.py — FastAPI app and POST /run-task endpoint.
# Validates task exists, runs two-stage pipeline, returns structured_data + final_output.
# Run from project root: cd /path/to/budget_trip_planner && uvicorn main:app --reload

import importlib.util
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

# Project root = directory containing this file (same as config.py and .env).
_PROJECT_ROOT = Path(__file__).resolve().parent
# Load .env so OPENAI_API_KEY is in os.environ before agent runs.
load_dotenv(_PROJECT_ROOT / ".env", override=True)
load_dotenv(Path.cwd() / ".env", override=True)

# Load project config by path so we don't import a wrong config from another cwd.
_spec = importlib.util.spec_from_file_location("_main_config", _PROJECT_ROOT / "config.py")
_main_config = importlib.util.module_from_spec(_spec)
sys.modules["_main_config"] = _main_config
_spec.loader.exec_module(_main_config)

from fastapi import FastAPI, HTTPException

from agent import run_task
from react_agent import ReActAgent
from schemas import RunReactRequest, RunReactResponse, RunTaskRequest, RunTaskResponse
from tasks import TASK_REGISTRY

react_agent = ReActAgent()

app = FastAPI(title=_main_config.APP_TITLE, version=_main_config.APP_VERSION)

_PLACEHOLDER_KEY = "your_openai_api_key_here"


@app.on_event("startup")
def _check_openai_key():
    """Fail fast at startup if OPENAI_API_KEY is not set (config.py or .env)."""
    key = (
        (os.environ.get("OPENAI_API_KEY") or "").strip()
        or (_main_config.OPENAI_API_KEY or "").strip()
    )
    if not key or key == _PLACEHOLDER_KEY:
        raise RuntimeError(
            "OPENAI_API_KEY is not set. Set it in config.py or in a .env file in the project root."
        )


@app.get("/")
def root():
    """Health check; lists available tasks."""
    return {"status": "ok", "tasks": list(TASK_REGISTRY.keys())}


@app.post("/run-task", response_model=RunTaskResponse)
def run_task_endpoint(body: RunTaskRequest) -> RunTaskResponse:
    """
    Run a registered task: Stage 1 extraction -> Pydantic validation -> Stage 2 processing.
    Stage 2 receives only validated JSON; tool calling is limited to one round.
    """
    if body.task_name not in TASK_REGISTRY:
        raise HTTPException(status_code=400, detail=f"Unknown task: {body.task_name}")
    try:
        result = run_task(body.task_name, body.user_input)
        return RunTaskResponse(**result)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))


@app.post("/run-react", response_model=RunReactResponse)
def run_react_endpoint(body: RunReactRequest) -> RunReactResponse:
    """
    Run the ReAct agent on user input. Returns full reasoning trace including
    Thought, Action, Observation, and Final Answer.
    """
    output = react_agent.run(body.user_input)
    return RunReactResponse(output=output)
