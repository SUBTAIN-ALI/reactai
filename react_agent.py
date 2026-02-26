# react_agent.py — Standalone ReAct (Reason + Act) agent using OpenAI and project tools.
# Loop: Thought -> Action (tool) -> Observation -> repeat until Final Answer or MAX_STEPS.

import json
import os

from openai import OpenAI

from config import OPENAI_API_KEY, OPENAI_MODEL
from tools import OPENAI_TOOL_DEFINITIONS, TOOL_IMPLEMENTATIONS

# Maximum reasoning steps to prevent infinite loops.
MAX_STEPS = 5

# Only these tools may be executed; reject any other tool name.
ALLOWED_TOOLS = set(TOOL_IMPLEMENTATIONS.keys())

REACT_SYSTEM_PROMPT = """You must strictly follow this structure:

Thought: <reasoning>
Action: <tool_name + arguments>   (only if tool is needed)
Observation: <result of tool>
...
Final Answer: <final response>

Rules:
- Always start with Thought.
- If data is required, use Action.
- Never hallucinate tool results.
- Only use tools provided.
- Continue reasoning until Final Answer.
- Do not skip steps."""


def _build_trace(messages: list[dict]) -> str:
    """Build full reasoning trace from conversation: assistant content + tool observations."""
    parts = []
    for msg in messages:
        role = msg.get("role")
        if role == "assistant":
            content = msg.get("content") or ""
            if content.strip():
                parts.append(content.strip())
        elif role == "tool":
            content = msg.get("content") or ""
            parts.append(f"Observation: {content}")
    return "\n\n".join(parts) if parts else ""


def _execute_tool(name: str, arguments: str) -> str:
    """Validate tool name and run it; return result as string."""
    if name not in ALLOWED_TOOLS:
        return f"Error: tool '{name}' is not allowed."
    try:
        args = json.loads(arguments) if isinstance(arguments, str) else arguments
        result = TOOL_IMPLEMENTATIONS[name](**args)
        return str(result)
    except Exception as e:
        return f"Error: {e}"


class ReActAgent:
    """ReAct agent: multi-step reasoning with tool calls until Final Answer or step limit."""

    def __init__(self):
        api_key = (os.environ.get("OPENAI_API_KEY") or OPENAI_API_KEY or "").strip()
        self._client = OpenAI(api_key=api_key)

    def run(self, user_input: str) -> str:
        """
        Run ReAct loop. Returns full reasoning trace (Thought, Action, Observation, Final Answer)
        or "Max reasoning steps exceeded." if MAX_STEPS is hit.
        """
        messages = [
            {"role": "system", "content": REACT_SYSTEM_PROMPT},
            {"role": "user", "content": user_input},
        ]

        for _ in range(MAX_STEPS):
            response = self._client.chat.completions.create(
                model=OPENAI_MODEL,
                messages=messages,
                tools=OPENAI_TOOL_DEFINITIONS,
                tool_choice="auto",
            )
            choice = response.choices[0]
            msg = choice.message

            # Build assistant message dict for next request (API expects specific shape).
            assistant_msg = {
                "role": "assistant",
                "content": msg.content if msg.content else None,
            }
            if getattr(msg, "tool_calls", None):
                assistant_msg["tool_calls"] = [
                    {
                        "id": tc.id,
                        "type": getattr(tc, "type", "function"),
                        "function": {
                            "name": tc.function.name,
                            "arguments": tc.function.arguments,
                        },
                    }
                    for tc in msg.tool_calls
                ]
            messages.append(assistant_msg)

            if not getattr(msg, "tool_calls", None):
                # No tool calls: treat as final answer and return full trace.
                return _build_trace(messages)

            # Execute each tool call and append tool results.
            for tc in msg.tool_calls:
                name = tc.function.name
                args_str = tc.function.arguments or "{}"
                result = _execute_tool(name, args_str)
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tc.id,
                        "content": result,
                    }
                )

        return "Max reasoning steps exceeded."
