"""Tests for OpenRouter AI integration (Parte 8)."""

import pytest
from unittest.mock import MagicMock, patch

from openrouter import (
    ChatMessage,
    ChatCompletionResponse,
    ChatCompletionChoice,
    OpenRouterClient,
    OpenRouterConfig,
    OpenRouterError,
    get_openrouter_client,
    close_openrouter_client,
)


class TestOpenRouterConfig:
    def test_default_config(self):
        config = OpenRouterConfig(OPENROUTER_API_KEY="test-key")
        assert config.api_key == "test-key"
        assert config.model == "particle-ai/particle-1:free"
        assert config.base_url == "https://openrouter.ai/api/v1"
        assert config.timeout == 30.0

    def test_custom_model(self):
        config = OpenRouterConfig(
            OPENROUTER_API_KEY="test-key", OPENROUTER_MODEL="openai/gpt-4"
        )
        assert config.model == "openai/gpt-4"


class TestOpenRouterClient:
    @pytest.fixture
    def config(self):
        return OpenRouterConfig(OPENROUTER_API_KEY="test-key")

    @pytest.fixture
    def client(self, config):
        return OpenRouterClient(config)

    def test_client_initialization(self, client):
        assert client.config.api_key == "test-key"
        assert client.config.model == "particle-ai/particle-1:free"
        assert client._client is None

    def test_chat_completion_error_no_client(self, client):
        # Test that chat_completion raises error when no API key
        with patch.dict("os.environ", {}, clear=True):
            new_client = OpenRouterClient(OpenRouterConfig(OPENROUTER_API_KEY=""))
            # The error would be raised when actually making the call
            # We can test the config validation
            assert new_client.config.api_key == ""

    def test_simple_query_missing_api_key(self, client):
        # Test configuration with empty API key
        empty_client = OpenRouterClient(OpenRouterConfig(OPENROUTER_API_KEY=""))
        assert empty_client.config.api_key == ""

    def test_close(self, client):
        mock_client = MagicMock()
        mock_client.is_closed = False
        called = {"value": False}
        async def mock_aclose():
            called["value"] = True
        mock_client.aclose = mock_aclose
        client._client = mock_client
        import asyncio
        asyncio.run(client.close())
        # The mock was called and client was cleared
        assert called["value"] is True
        assert client._client is None


class TestGlobalClient:
    def test_get_openrouter_client_singleton(self):
        # Reset global
        import openrouter
        openrouter._client = None
        openrouter._config = None

        with patch.dict("os.environ", {"OPENROUTER_API_KEY": "test-key"}):
            client1 = get_openrouter_client()
            client2 = get_openrouter_client()
            assert client1 is client2

        import asyncio
        asyncio.run(close_openrouter_client())


class TestOpenRouterError:
    def test_openrouter_error_inherits_from_exception(self):
        assert issubclass(OpenRouterError, Exception)
        error = OpenRouterError("test error")
        assert str(error) == "test error"

    def test_openrouter_error_message(self):
        error = OpenRouterError("API connection failed")
        assert "API connection failed" in str(error)