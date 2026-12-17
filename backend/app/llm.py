
import logging
import os
import time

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


def extract_answer(result):
    """Safely extract generated text from an OpenRouter response."""

    if not isinstance(result, dict):
        return None

    choices = result.get("choices")

    if not isinstance(choices, list) or not choices:
        logger.warning(
            "OpenRouter returned no choices. Response ID: %s",
            result.get("id")
        )
        return None

    choice = choices[0]

    if not isinstance(choice, dict):
        return None

    message = choice.get("message")

    if not isinstance(message, dict):
        return None

    content = message.get("content")

    # Standard response: content is a string
    if isinstance(content, str) and content.strip():
        return content.strip()

    # Some providers return content as a list of text blocks
    if isinstance(content, list):
        text_parts = []

        for part in content:
            if isinstance(part, dict) and isinstance(part.get("text"), str):
                text_parts.append(part["text"])

        answer = "\n".join(text_parts).strip()

        if answer:
            return answer

    logger.warning(
        "OpenRouter returned empty content. "
        "Finish reason: %s | Message keys: %s | Response ID: %s",
        choice.get("finish_reason"),
        list(message.keys()),
        result.get("id")
    )

    return None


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

    # Try at most twice if OpenRouter returns an empty answer
    max_attempts = 2

    for attempt in range(1, max_attempts + 1):

        start_time = time.perf_counter()

        try:
            response = httpx.post(
                OPENROUTER_URL,
                headers=headers,
                json=payload,
                timeout=60.0,
            )

            elapsed = time.perf_counter() - start_time

            logger.info(
                "OpenRouter request completed in %.2f seconds "
                "(attempt %s/%s).",
                elapsed,
                attempt,
                max_attempts
            )

            response.raise_for_status()

            result = response.json()

            answer = extract_answer(result)

            if answer:
                return answer

            if attempt < max_attempts:
                logger.warning(
                    "Empty OpenRouter response. Retrying..."
                )
                time.sleep(1)
                continue

            raise OpenRouterError(
                "OpenRouter returned an empty response after retrying."
            )

        except httpx.TimeoutException as error:
            logger.error(
                "OpenRouter request timed out after %.2f seconds.",
                time.perf_counter() - start_time,
            )
            raise OpenRouterTimeoutError(
                "The language model request timed out."
            ) from error

        except httpx.HTTPStatusError as error:
            logger.error(
                "OpenRouter returned HTTP status %s. Response: %s",
                error.response.status_code,
                error.response.text[:1000]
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

        except (ValueError, TypeError) as error:
            logger.exception(
                "Could not parse OpenRouter response."
            )
            raise OpenRouterError(
                "OpenRouter returned an invalid response."
            ) from error

    raise OpenRouterError("OpenRouter could not generate a response.")
