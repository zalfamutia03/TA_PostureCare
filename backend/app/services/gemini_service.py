
import httpx
import httpx2

from google import genai
from google.genai import types, errors

from app.config import settings


class GeminiConfigurationError(Exception):
    pass


class GeminiGenerationError(Exception):
    pass


class GeminiRateLimitError(GeminiGenerationError):
    pass


class GeminiTimeoutError(GeminiGenerationError):
    pass


def generate_recommendation(prompt: str) -> str:
    if not settings.GEMINI_API_KEY.strip():
        raise GeminiConfigurationError(
            "Gemini API key is not configured"
        )

    client = None

    try:
        client = genai.Client(
            api_key=settings.GEMINI_API_KEY,
            http_options=types.HttpOptions(
                timeout=settings.GEMINI_TIMEOUT_MS,
            ),
        )

        response = client.models.generate_content(
            model=settings.GEMINI_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.3,
                max_output_tokens=1024,
            ),
        )

        recommendation = (response.text or "").strip()

        if not recommendation:
            raise GeminiGenerationError(
                "Gemini returned an empty recommendation"
            )

        return recommendation

    except GeminiGenerationError:
        raise

    except errors.APIError as exc:
        if exc.code == 429:
            raise GeminiRateLimitError(
                "Gemini API rate limit exceeded"
            ) from exc

        if exc.code in (408, 504):
            raise GeminiTimeoutError(
                "Gemini API request timed out"
            ) from exc

        raise GeminiGenerationError(
            "Failed to generate AI recommendation"
        ) from exc

    except (
        TimeoutError,
        httpx.TimeoutException,
        httpx2.TimeoutException,
    ) as exc:
        raise GeminiTimeoutError(
            "Gemini API request timed out"
        ) from exc

    except Exception as exc:
        raise GeminiGenerationError(
            "Failed to generate AI recommendation"
        ) from exc

    finally:
        if client is not None:
            client.close()
