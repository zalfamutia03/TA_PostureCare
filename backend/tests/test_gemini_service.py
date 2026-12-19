
import importlib
from unittest.mock import Mock

import pytest
from google.genai import errors

from app.config import settings
from app.services import gemini_service
from app.services.gemini_service import (
    generate_recommendation,
    GeminiConfigurationError,
    GeminiGenerationError,
    GeminiRateLimitError,
    GeminiTimeoutError,
)


@pytest.fixture
def mock_client(monkeypatch):
    monkeypatch.setattr(
        settings, "GEMINI_API_KEY", "test-api-key"
    )

    client = Mock()
    factory = Mock(return_value=client)

    monkeypatch.setattr(
        gemini_service.genai, "Client", factory
    )

    return client, factory


# 1. Generasi rekomendasi berhasil
def test_generate_success(mock_client):
    client, factory = mock_client

    client.models.generate_content.return_value.text = (
        "Perbaiki posisi duduk secara berkala."
    )

    result = generate_recommendation("Prompt pengujian")

    assert result == (
        "Perbaiki posisi duduk secara berkala."
    )

    factory.assert_called_once()
    client.models.generate_content.assert_called_once()
    client.close.assert_called_once()


# 2. Konfigurasi generasi
def test_generation_configuration(mock_client):
    client, factory = mock_client

    client.models.generate_content.return_value.text = (
        "Rekomendasi pengujian."
    )

    generate_recommendation("Prompt pengujian")

    client_kwargs = factory.call_args.kwargs

    assert client_kwargs["api_key"] == "test-api-key"
    assert (
        client_kwargs["http_options"].timeout
        == settings.GEMINI_TIMEOUT_MS
    )

    kwargs = (
        client.models.generate_content.call_args.kwargs
    )

    assert kwargs["model"] == settings.GEMINI_MODEL
    assert kwargs["contents"] == "Prompt pengujian"
    assert kwargs["config"].temperature == pytest.approx(0.3)
    assert kwargs["config"].max_output_tokens == 1024


# 3. API key tidak tersedia
@pytest.mark.parametrize("api_key", ["", "   "])
def test_missing_api_key(
    monkeypatch, mock_client, api_key
):
    client, factory = mock_client

    monkeypatch.setattr(
        settings, "GEMINI_API_KEY", api_key
    )

    with pytest.raises(GeminiConfigurationError):
        generate_recommendation("Prompt pengujian")

    factory.assert_not_called()


# 4. Respons kosong
@pytest.mark.parametrize("response_text", [None, "", "   "])
def test_empty_response(mock_client, response_text):
    client, _ = mock_client

    client.models.generate_content.return_value.text = (
        response_text
    )

    with pytest.raises(GeminiGenerationError):
        generate_recommendation("Prompt pengujian")

    client.close.assert_called_once()


# 5. Pembersihan whitespace
def test_response_whitespace(mock_client):
    client, _ = mock_client

    client.models.generate_content.return_value.text = (
        "  Rekomendasi pengujian. \n"
    )

    assert generate_recommendation(
        "Prompt pengujian"
    ) == "Rekomendasi pengujian."

    client.close.assert_called_once()


# 6. Timeout Python
def test_generation_timeout(mock_client):
    client, _ = mock_client

    client.models.generate_content.side_effect = (
        TimeoutError("Request timed out")
    )

    with pytest.raises(GeminiTimeoutError):
        generate_recommendation("Prompt pengujian")

    client.close.assert_called_once()


# 7. Error umum dengan pesan rate limit
def test_generation_rate_limit(mock_client):
    client, _ = mock_client

    client.models.generate_content.side_effect = (
        RuntimeError("429 RESOURCE_EXHAUSTED")
    )

    with pytest.raises(GeminiGenerationError) as exc:
        generate_recommendation("Prompt pengujian")

    assert type(exc.value) is GeminiGenerationError

    client.close.assert_called_once()


# 8. Kegagalan koneksi
def test_generation_connection_error(mock_client):
    client, _ = mock_client

    client.models.generate_content.side_effect = (
        ConnectionError("Connection failed")
    )

    with pytest.raises(GeminiGenerationError):
        generate_recommendation("Prompt pengujian")

    client.close.assert_called_once()


# 9. Kegagalan inisialisasi client
def test_client_initialization_error(mock_client):
    client, factory = mock_client

    factory.side_effect = RuntimeError(
        "Client initialization failed"
    )

    with pytest.raises(GeminiGenerationError):
        generate_recommendation("Prompt pengujian")

    client.models.generate_content.assert_not_called()
    client.close.assert_not_called()


# 10. Rate limit SDK Gemini
def test_sdk_rate_limit(mock_client):
    client, _ = mock_client

    client.models.generate_content.side_effect = (
        errors.ClientError(
            429,
            {
                "error": {
                    "code": 429,
                    "message": "Quota exceeded",
                    "status": "RESOURCE_EXHAUSTED",
                }
            },
        )
    )

    with pytest.raises(GeminiRateLimitError):
        generate_recommendation("Prompt pengujian")

    client.close.assert_called_once()


# 11. Timeout HTTP
@pytest.mark.parametrize("library", ["httpx", "httpx2"])
def test_sdk_http_timeout(mock_client, library):
    client, _ = mock_client

    http_library = importlib.import_module(library)

    client.models.generate_content.side_effect = (
        http_library.ReadTimeout("Request timed out")
    )

    with pytest.raises(GeminiTimeoutError):
        generate_recommendation("Prompt pengujian")

    client.close.assert_called_once()


# 12. Timeout dari respons API
@pytest.mark.parametrize("code", [408, 504])
def test_sdk_api_timeout(mock_client, code):
    client, _ = mock_client

    client.models.generate_content.side_effect = (
        errors.APIError(
            code,
            {
                "error": {
                    "code": code,
                    "message": "Request timed out",
                    "status": "DEADLINE_EXCEEDED",
                }
            },
        )
    )

    with pytest.raises(GeminiTimeoutError):
        generate_recommendation("Prompt pengujian")

    client.close.assert_called_once()


# 13. Kegagalan server Gemini
def test_sdk_server_error(mock_client):
    client, _ = mock_client

    client.models.generate_content.side_effect = (
        errors.ServerError(
            500,
            {
                "error": {
                    "code": 500,
                    "message": "Internal server error",
                    "status": "INTERNAL",
                }
            },
        )
    )

    with pytest.raises(GeminiGenerationError) as exc:
        generate_recommendation("Prompt pengujian")

    assert type(exc.value) is GeminiGenerationError

    client.close.assert_called_once()
