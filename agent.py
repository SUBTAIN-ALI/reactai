# agent.py — Two-stage prompt chaining: extraction + processing with single-round tool calling.
# Stage 2 receives ONLY validated structured JSON from Stage 1; no raw user input.

import importlib.util
import json
import os
import sys
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from openai import OpenAI

from tasks import TASK_REGISTRY, Task
from tools import TOOL_IMPLEMENTATIONS

# Project root = directory containing this file (same as config.py and .env).
_PROJECT_ROOT = Path(__file__).resolve().parent
# Load .env from project root and from cwd (for uvicorn started from other dirs).
load_dotenv(_PROJECT_ROOT / ".env", override=True)
load_dotenv(Path.cwd() / ".env", override=True)

_spec = importlib.util.spec_from_file_location("_project_config", _PROJECT_ROOT / "config.py")
_config = importlib.util.module_from_spec(_spec)
sys.modules["_project_config"] = _config
_spec.loader.exec_module(_config)

OPENAI_MODEL = _config.OPENAI_MODEL


def _get_client() -> OpenAI:
    # Prefer env (from .env), then config.py — both loaded from project root.
    api_key = (
        (os.environ.get("OPENAI_API_KEY") or "").strip()
        or (_config.OPENAI_API_KEY or "").strip()
    )
    if not api_key:
        raise ValueError(
            "OPENAI_API_KEY is not set. Set it in config.py or in a .env file in the project root."
        )
    return OpenAI(api_key=api_key)


def run_stage1_extraction(task: Task, user_input: str) -> dict[str, Any]:
    """
    Stage 1: Call LLM with extraction prompt and user input.
    Return validated structured data; raise on parse or validation failure.
    """
    client = _get_client()
    messages = [
        {"role": "user", "content": f"{task.extraction_prompt}\n\nUser message:\n{user_input}"}
    ]
    response = client.chat.completions.create(
        model=OPENAI_MODEL,
        messages=messages,
        temperature=0,
        response_format={"type": "json_object"},
    )
    raw = response.choices[0].message.content
    if not raw or not raw.strip():
        raise ValueError("Stage 1 returned empty content")
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError as e:
        raise ValueError(f"Stage 1 returned invalid JSON: {e}") from e
    # Validate with task schema (Pydantic).
    validated = task.schema.model_validate(parsed)
    return validated.model_dump()


def _execute_tool(name: str, arguments: dict[str, Any]) -> Any:
    """Execute a single tool by name; only tools in TOOL_IMPLEMENTATIONS are allowed."""
    if name not in TOOL_IMPLEMENTATIONS:
        raise ValueError(f"Tool not allowed: {name}")
    fn = TOOL_IMPLEMENTATIONS[name]
    return fn(**arguments)


def run_stage2_processing(
    task: Task, structured_data: dict[str, Any]
) -> str:
    """
    Stage 2: Call LLM with processing prompt and structured_data only (no raw user input).
    If task has tools, use tool_choice="auto" and run at most one round of tool calls.
    """
    client = _get_client()
    # Stage 2 input is only the validated JSON; never raw user input.
    data_str = json.dumps(structured_data, indent=2)
    system_content = task.processing_prompt
    user_content = f"Structured data:\n{data_str}"

    messages: list[dict[str, Any]] = [
        {"role": "system", "content": system_content},
        {"role": "user", "content": user_content},
    ]

    if task.tools:
        response = client.chat.completions.create(
            model=OPENAI_MODEL,
            messages=messages,
            temperature=0,
            tools=task.tools,
            tool_choice="auto",
        )
    else:
        response = client.chat.completions.create(
            model=OPENAI_MODEL,
            messages=messages,
            temperature=0,
        )

    choice = response.choices[0]
    msg = choice.message

    # No tool calls: return assistant content as final output.
    if not getattr(msg, "tool_calls", None) or not msg.tool_calls:
        return (msg.content or "").strip()

    # Single round of tool execution only; no recursive loops.
    messages.append({
        "role": "assistant",
        "content": msg.content or None,
        "tool_calls": [
            {"id": tc.id, "type": "function", "function": {"name": tc.function.name, "arguments": tc.function.arguments or "{}"}}
            for tc in msg.tool_calls
        ],
    })
    for tc in msg.tool_calls:
        name = tc.function.name
        try:
            args = json.loads(tc.function.arguments) if tc.function.arguments else {}
        except json.JSONDecodeError:
            args = {}
        result = _execute_tool(name, args)
        messages.append({
            "role": "tool",
            "tool_call_id": tc.id,
            "content": json.dumps({"result": result}),
        })

    # Get final answer from LLM after tool results.
    final_response = client.chat.completions.create(
        model=OPENAI_MODEL,
        messages=messages,
        temperature=0,
    )
    final_content = final_response.choices[0].message.content
    return (final_content or "").strip()


def run_task(task_name: str, user_input: str) -> dict[str, Any]:
    """
    Run the two-stage pipeline: extract -> validate -> process (with optional tools).
    Returns {"structured_data": ..., "final_output": ...}.
    """
    if task_name not in TASK_REGISTRY:
        raise ValueError(f"Unknown task: {task_name}")
    task = TASK_REGISTRY[task_name]
    structured_data = run_stage1_extraction(task, user_input)
    final_output = run_stage2_processing(task, structured_data)
    return {"structured_data": structured_data, "final_output": final_output}
