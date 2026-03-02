# config.py — Application and OpenAI settings.
# Set OPENAI_API_KEY in your .env file or environment variables.

import os
from typing import Optional

# Load API key from environment variable.
OPENAI_API_KEY: Optional[str] = os.getenv("OPENAI_API_KEY")

# Model used for Stage 1 (extraction) and Stage 2 (processing).
OPENAI_MODEL: str = "gpt-4o-mini"

# FastAPI app metadata (optional).
APP_TITLE: str = "Prompt Chaining Agent"
APP_VERSION: str = "1.0.0"
