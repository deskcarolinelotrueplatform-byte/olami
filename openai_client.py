import logging
from openai import AsyncOpenAI, OpenAIError
from config import get_settings
from knowledge_base import SYSTEM_INSTRUCTIONS

logger = logging.getLogger(__name__)
_client: AsyncOpenAI | None = None


def get_openai_client() -> AsyncOpenAI:
    global _client
    if _client is None:
        settings = get_settings()
        options = {"api_key": settings.openai_api_key, "timeout": 45.0, "max_retries": 2}
        if settings.openai_base_url:
            options["base_url"] = settings.openai_base_url
        _client = AsyncOpenAI(**options)
    return _client


async def generate_answer(history: list[dict[str, str]]) -> str:
    settings = get_settings()
    client = get_openai_client()
    try:
        response = await client.responses.create(
            model=settings.openai_model,
            instructions=SYSTEM_INSTRUCTIONS,
            input=history,
            max_output_tokens=700,
        )
        answer = (response.output_text or "").strip()
        if not answer:
            raise RuntimeError("OpenAI returned an empty text response")
        return answer
    except OpenAIError:
        logger.exception("OpenAI API request failed")
        raise


async def close_openai_client() -> None:
    global _client
    if _client is not None:
        await _client.close()
        _client = None
