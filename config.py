# config.py — Application and OpenAI settings.
# Set OPENAI_API_KEY directly below; it is used where the client is created (agent.py).

from typing import Optional

# Set your key here. Used when creating the OpenAI client in agent.py.
OPENAI_API_KEY: Optional[str] = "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"

# Model used for Stage 1 (extraction) and Stage 2 (processing).
OPENAI_MODEL: str = "gpt-4o-mini"

# FastAPI app metadata (optional).
APP_TITLE: str = "Prompt Chaining Agent"
APP_VERSION: str = "1.0.0"
