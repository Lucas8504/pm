"""OpenRouter AI client for the Kanban board."""

import os
import httpx
from typing import Optional, List
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class OpenRouterConfig(BaseSettings):
    api_key: str = Field(default="", alias="OPENROUTER_API_KEY")
    base_url: str = "https://openrouter.ai/api/v1"
    # Modelos gratuitos que suelen funcionar (ver https://openrouter.ai/models filtrando por "Free"):
    # - nvidia/nemotron-3-ultra:free
    # - nvidia/nemotron-3-8b:free  
    # - particle-ai/particle-1:free
    # - grhino/grhino-7b:free
    model: str = Field(default="nvidia/nemotron-3-ultra:free", alias="OPENROUTER_MODEL")
    timeout: float = 30.0

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="allow",
    )


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatCompletionRequest(BaseModel):
    model: str
    messages: List[ChatMessage]
    temperature: float = 0.7
    max_tokens: int = 1000


class ChatCompletionChoice(BaseModel):
    index: int
    message: ChatMessage
    finish_reason: Optional[str] = None


class ChatCompletionResponse(BaseModel):
    id: str
    object: str
    created: int
    model: str
    choices: List[ChatCompletionChoice]
    usage: Optional[dict] = None


class OpenRouterClient:
    def __init__(self, config: Optional[OpenRouterConfig] = None):
        self.config = config or OpenRouterConfig()
        self._client: Optional[httpx.AsyncClient] = None

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                base_url=self.config.base_url,
                headers={
                    "Authorization": f"Bearer {self.config.api_key}",
                    "Content-Type": "application/json",
                },
                timeout=self.config.timeout,
            )
        return self._client

    async def close(self):
        if self._client and not self._client.is_closed:
            await self._client.aclose()
            self._client = None

    async def chat_completion(
        self,
        messages: List[ChatMessage],
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 1000,
    ) -> ChatCompletionResponse:
        """Send a chat completion request to OpenRouter."""
        client = await self._get_client()
        
        request = ChatCompletionRequest(
            model=model or self.config.model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )

        response = await client.post(
            "/chat/completions",
            json=request.model_dump(exclude_none=True),
        )
        
        if response.status_code != 200:
            error_text = response.text
            raise OpenRouterError(
                f"OpenRouter API error: {response.status_code} - {error_text}"
            )
        
        return ChatCompletionResponse(**response.json())

    async def simple_query(self, prompt: str, model: Optional[str] = None) -> str:
        """Send a simple prompt and return the response text."""
        messages = [ChatMessage(role="user", content=prompt)]
        response = await self.chat_completion(messages, model=model)
        
        if not response.choices:
            raise OpenRouterError("No choices returned from OpenRouter")
        
        return response.choices[0].message.content


class OpenRouterError(Exception):
    """Exception raised for OpenRouter API errors."""
    pass


# Global instance
_config: Optional[OpenRouterConfig] = None
_client: Optional[OpenRouterClient] = None


def get_openrouter_config() -> OpenRouterConfig:
    global _config
    if _config is None:
        _config = OpenRouterConfig()
    return _config


def get_openrouter_client() -> OpenRouterClient:
    global _client
    if _client is None:
        _client = OpenRouterClient(get_openrouter_config())
    return _client


async def close_openrouter_client():
    global _client
    if _client:
        await _client.close()
        _client = None