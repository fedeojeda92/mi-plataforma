"""Google Gemini via the generateContent REST API. Has a free tier, great for development.

API docs: https://ai.google.dev/api/generate-content
"""

from collections.abc import Iterator, Sequence

import httpx

from app.llm.types import Completion, Message


class GeminiProvider:
    name = "gemini"

    def __init__(
        self,
        api_key: str,
        model: str = "gemini-2.5-flash",
        base_url: str = "https://generativelanguage.googleapis.com",
        client: httpx.Client | None = None,
        timeout: float = 120.0,
    ) -> None:
        """TODO (Kata 2): igual que Anthropic, valida la key. El header es x-goog-api-key."""
        self.model = model
        self._client = client or httpx.Client(base_url=base_url, timeout=timeout)

    def complete(self, messages: Sequence[Message], max_tokens: int = 1024) -> Completion:
        """TODO (Kata 2): POST /v1beta/models/{model}:generateContent

        Cuerpo:
          "contents": [{"role": "user" | "model", "parts": [{"text": ...}]}]
              (el rol assistant se llama "model" en Gemini)
          "systemInstruction": {"parts": [{"text": system}]}   (solo si hay system)
          "generationConfig": {"maxOutputTokens": max_tokens}
        Respuesta:
          candidates[0].content.parts -> une todos los "text"
          usageMetadata.promptTokenCount / candidatesTokenCount -> tokens
          candidates[0].finishReason -> motivo de corte
        """
        raise NotImplementedError("Kata 2: implementa GeminiProvider.complete")

    def stream(self, messages: Sequence[Message], max_tokens: int = 1024) -> Iterator[str]:
        """Simplificación permitida: devuelve la respuesta completa como un único pedazo.

        Desafío opcional: streaming real con streamGenerateContent?alt=sse.
        """
        yield self.complete(messages, max_tokens).text
