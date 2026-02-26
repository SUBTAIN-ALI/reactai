# tools.py — Deterministic backend functions and OpenAI tool schemas.
# Tools are invoked only from Stage 2; no raw user input is passed here.

from typing import Any


# --- Deterministic implementations (simulated values) ---

def get_flight_cost(city: str) -> int:
    """Return simulated flight cost in USD for the given city."""
    # Deterministic: same city always returns same value.
    base = 200
    city_hash = sum(ord(c) for c in city.lower()) % 500
    return base + city_hash


def get_hotel_cost(city: str, duration_days: int) -> int:
    """Return simulated hotel cost in USD for city and duration."""
    base_per_night = 80
    city_mult = 100 + (sum(ord(c) for c in city.lower()) % 50)
    return (base_per_night * duration_days) + (city_mult * (duration_days // 3))


def get_food_cost(duration_days: int) -> int:
    """Return simulated food cost in USD for the duration."""
    return 45 * duration_days


# --- Tool name to callable mapping (used by agent to execute tools) ---
TOOL_IMPLEMENTATIONS: dict[str, Any] = {
    "get_flight_cost": get_flight_cost,
    "get_hotel_cost": get_hotel_cost,
    "get_food_cost": get_food_cost,
}


# --- OpenAI tool definitions (for Chat Completions tool_choice) ---
# Only these tools are ever sent to the model; no arbitrary tool names.

OPENAI_TOOL_DEFINITIONS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "get_flight_cost",
            "description": "Get the flight cost in USD for a given destination city.",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {"type": "string", "description": "Destination city name"},
                },
                "required": ["city"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_hotel_cost",
            "description": "Get the hotel cost in USD for a city and number of nights.",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {"type": "string", "description": "Destination city name"},
                    "duration_days": {"type": "integer", "description": "Number of days/nights"},
                },
                "required": ["city", "duration_days"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_food_cost",
            "description": "Get estimated food cost in USD for the trip duration in days.",
            "parameters": {
                "type": "object",
                "properties": {
                    "duration_days": {"type": "integer", "description": "Number of days"},
                },
                "required": ["duration_days"],
            },
        },
    },
]
