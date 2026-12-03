"""Anthropic Claude via the Messages API, called with plain HTTP to understand what happens.

In production you would usually use the official SDK (`anthropic` package);
here we build it by hand once so the SDK is no longer a black box.
API docs: https://docs.claude.com/en/api/messages
"""

from collections.abc import Iterator, Sequence

import httpx

from app.llm.types import Completion, Message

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
        self.model = model
        self._client = client or httpx.Client(base_url=base_url, timeout=timeout)

    def complete(self, messages: Sequence[Message], max_tokens: int = 1024) -> Completion:
        """TODO (Kata 2): POST /v1/messages.

        Cuerpo: {"model", "max_tokens", "messages": [...sin los de rol system...]}
                y, si hay, "system": "<texto del system prompt>" (usa split_system de app.llm.base).
        Respuesta: "content" es una LISTA de bloques; el texto está en los de type == "text".
                   Tokens en usage.input_tokens / usage.output_tokens. Motivo en stop_reason.
        """
        raise NotImplementedError("Kata 2: implementa AnthropicProvider.complete")

    def stream(self, messages: Sequence[Message], max_tokens: int = 1024) -> Iterator[str]:
        """TODO (Kata 3): mismo cuerpo + "stream": True.

        La respuesta son Server-Sent Events: líneas "event: ..." y "data: {json}".
        - content_block_delta con delta.type == "text_delta" -> yield delta.text
        - type == "error" -> lanza ProviderError (retryable si es "overloaded_error")
        - message_stop -> termina
        - Cualquier otro evento (ping, thinking...) se ignora.
        """
        raise NotImplementedError("Kata 3: implementa AnthropicProvider.stream")
