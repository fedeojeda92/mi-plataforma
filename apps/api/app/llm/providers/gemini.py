"""Google Gemini via the generateContent REST API. Has a free tier, great for development.

API docs: https://ai.google.dev/api/generate-content
"""

from collections.abc import Iterator, Sequence
from typing import Any

import httpx

from app.llm.base import split_system
from app.llm.http import post_json
from app.llm.types import Completion, Message, Usage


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
        if not api_key:
            raise ValueError("GeminiProvider needs an API key (set GEMINI_API_KEY).")
        self._headers = {
            "x-goog-api-key": api_key,
            "content-type": "application/json",
        }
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
        system, rest = split_system(messages)
        body: dict[str, Any] = {
            "contents": [
                {
                    "role": "model" if m.role == "assistant" else "user",
                    "parts": [{"text": m.content}],
                }
                for m in rest
            ],
            "generationConfig": {"maxOutputTokens": max_tokens},
        }
        if system:
            body["systemInstruction"] = {"parts": [{"text": system}]}

        url = f"/v1beta/models/{self.model}:generateContent"
        data = post_json(self.name, self._client, url, json=body, headers=self._headers)

        candidate = data["candidates"][0]
        text = "".join(p.get("text", "") for p in candidate["content"]["parts"])
        usage = data.get("usageMetadata", {})
        return Completion(
            text=text,
            provider=self.name,
            model=self.model,
            usage=Usage(
                input_tokens=usage.get("promptTokenCount", 0),
                output_tokens=usage.get("candidatesTokenCount", 0),
            ),
            stop_reason=candidate.get("finishReason"),
        )

    def stream(self, messages: Sequence[Message], max_tokens: int = 1024) -> Iterator[str]:
        """Simplificación permitida: devuelve la respuesta completa como un único pedazo.

        Desafío opcional: streaming real con streamGenerateContent?alt=sse.
        """
        yield self.complete(messages, max_tokens).text
