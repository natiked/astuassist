
import logging
import os

import httpx
from dotenv import load_dotenv


load_dotenv()

logger = logging.getLogger(__name__)

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL")
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"


class OpenRouterError(Exception):
    """Raised when OpenRouter cannot generate a valid response."""


class OpenRouterTimeoutError(OpenRouterError):
    """Raised when OpenRouter takes too long to respond."""


def generate_response(messages):

    if not OPENROUTER_API_KEY:
        raise OpenRouterError("OpenRouter API key is missing.")

    if not OPENROUTER_MODEL:
        raise OpenRouterError("OpenRouter model is missing.")

    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
    }

    payload = {
        "model": OPENROUTER_MODEL,
        "messages": messages,
        "temperature": 0.2,
    }

    try:
        response = httpx.post(
            OPENROUTER_URL,
            headers=headers,
            json=payload,
            timeout=60.0,
        )

        response.raise_for_status()

        result = response.json()
        answer = result["choices"][0]["message"]["content"]

        if not isinstance(answer, str) or not answer.strip():
            raise OpenRouterError("OpenRouter returned an empty response.")

        return answer

    except httpx.TimeoutException as error:
        logger.error("OpenRouter request timed out.")
        raise OpenRouterTimeoutError(
            "The language model request timed out."
        ) from error

    except httpx.HTTPStatusError as error:
        logger.error(
            "OpenRouter returned HTTP status %s.",
            error.response.status_code,
        )
        raise OpenRouterError(
            "OpenRouter returned an unsuccessful response."
        ) from error

    except httpx.RequestError as error:
        logger.error(
            "Could not connect to OpenRouter: %s",
            type(error).__name__,
        )
        raise OpenRouterError(
            "Could not connect to OpenRouter."
        ) from error

    except (KeyError, IndexError, TypeError, ValueError) as error:
        logger.error(
            "Unexpected OpenRouter response format: %s",
            type(error).__name__,
        )
        raise OpenRouterError(
            "OpenRouter returned an invalid response."
        ) from error
