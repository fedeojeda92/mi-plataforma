"""Anthropic Claude via the Messages API, called with plain HTTP to understand what happens.

In production you would usually use the official SDK (`anthropic` package);
here we build it by hand once so the SDK is no longer a black box.
API docs: https://docs.claude.com/en/api/messages
"""

import json
from collections.abc import Iterator, Sequence
from typing import Any

import httpx

from app.llm.base import split_system
from app.llm.errors import ProviderError
from app.llm.http import post_json, stream_post
from app.llm.types import Completion, Message, Usage

API_VERSION = "2026-10-21"


class AnthropicProvider:
    name = "anthropic"

    def __init__(
        self,
        api_key: str,
        model: str = "claude-haiku-5-5",
        base_url: str = "https://api.anthropic.com",
        client: httpx.Client | None = None,
        timeout: float = 120.0,
    ) -> None:
        """TODO (Kata 2): si api_key está vacía, lanza ValueError con un mensaje claro.

        Guarda los headers que necesita cada petición:
        x-api-key, anthropic-version (API_VERSION) y content-type: application/json.
        """
        if not api_key:
            raise ValueError("AnthropicProvider needs an API key (set ANTHROPIC_API_KEY).")
        self._headers = {
            "x-api-key": api_key,
            "anthropic-version": API_VERSION,
            "content-type": "application/json",
        }
        self.model = model
        self._client = client or httpx.Client(base_url=base_url, timeout=timeout)

    def complete(self, messages: Sequence[Message], max_tokens: int = 1024) -> Completion:
        """TODO (Kata 2): POST /v1/messages.

        Cuerpo: {"model", "max_tokens", "messages": [...sin los de rol system...]}
                y, si hay, "system": "<texto del system prompt>" (usa split_system de app.llm.base).
        Respuesta: "content" es una LISTA de bloques; el texto está en los de type == "text".
                   Tokens en usage.input_tokens / usage.output_tokens. Motivo en stop_reason.
        """
        system, rest = split_system(messages)
        body: dict[str, Any] = {
            "model": self.model,
            "max_tokens": max_tokens,
            "messages": [{"role": m.role, "content": m.content} for m in rest],
        }
        if system:
            body["system"] = system

        data = post_json(self.name, self._client, "/v1/messages", json=body, headers=self._headers)

        text = "".join(b["text"] for b in data["content"] if b["type"] == "text")
        usage = data.get("usage", {})
        return Completion(
            text=text,
            provider=self.name,
            model=self.model,
            usage=Usage(
                input_tokens=usage.get("input_tokens", 0),
                output_tokens=usage.get("output_tokens", 0),
            ),
            stop_reason=data.get("stop_reason"),
        )

    def stream(self, messages: Sequence[Message], max_tokens: int = 1024) -> Iterator[str]:
        """TODO (Kata 3): mismo cuerpo + "stream": True.

        La respuesta son Server-Sent Events: líneas "event: ..." y "data: {json}".
        - content_block_delta con delta.type == "text_delta" -> yield delta.text
        - type == "error" -> lanza ProviderError (retryable si es "overloaded_error")
        - message_stop -> termina
        - Cualquier otro evento (ping, thinking...) se ignora.
        """
        system, rest = split_system(messages)
        body: dict[str, Any] = {
            "model": self.model,
            "max_tokens": max_tokens,
            "messages": [{"role": m.role, "content": m.content} for m in rest],
            "stream": True,
        }
        if system:
            body["system"] = system

        with stream_post(
            self.name, self._client, "/v1/messages", json=body, headers=self._headers
        ) as response:
            for line in response.iter_lines():
                if not line.startswith("data:"):
                    continue
                event = json.loads(line[5:].strip())
                kind = event.get("type")

                if kind == "content_block_delta" and event["delta"].get("type") == "text_delta":
                    yield event["delta"]["text"]
                elif kind == "error":
                    error = event.get("error", {})
                    raise ProviderError(
                        self.name,
                        error.get("message", "stream error"),
                        retryable=error.get("type") == "overloaded_error",
                    )
                elif kind == "message_stop":
                    return
