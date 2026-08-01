"""
Centralised AI client helper.

Priority logic:
  1. Use OpenAI if OPENAI_API_KEY is set.
  2. Fall back to Groq ONLY if OpenAI key is absent.

This deliberately reverses the old Groq-first priority so that OpenAI
(with higher rate limits) is always preferred when both keys are present.
"""
import logging
from openai import AsyncOpenAI
from app.core.config import settings

logger = logging.getLogger("ai_client")


def get_ai_client() -> tuple[AsyncOpenAI, str]:
    """
    Returns (client, model_name) ready for chat completions.

    Uses OpenAI by default; falls back to Groq only when OpenAI key is absent.
    """
    if settings.OPENAI_API_KEY:
        logger.debug("AI Client: Using OpenAI (gpt-4o-mini)")
        client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        model = "gpt-4o-mini"
        return client, model

    if settings.GROQ_API_KEY:
        logger.warning("AI Client: OpenAI key not found — falling back to Groq")
        client = AsyncOpenAI(
            api_key=settings.GROQ_API_KEY,
            base_url="https://api.groq.com/openai/v1"
        )
        model = "llama-3.3-70b-versatile"
        return client, model

    raise ValueError(
        "No AI API key configured. Set OPENAI_API_KEY (recommended) "
        "or GROQ_API_KEY in your .env file."
    )
