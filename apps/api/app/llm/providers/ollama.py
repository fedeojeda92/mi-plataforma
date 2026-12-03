"""Ollama: open-source models running locally. Free and unlimited, perfect for development.

API docs: https://github.com/ollama/ollama/blob/main/docs/api.md
"""

import json
from collections.abc import Iterator, Sequence

import httpx

from app.llm.http import post_json, stream_post
from app.llm.types import Completion, Message, Usage


class OllamaProvider:
    name = "ollama"

    def __init__(
        self,
        model: str = "llama3.2",
        base_url: str = "http://localhost:11434",
        client: httpx.Client | None = None,
        timeout: float = 120.0,
    ) -> None:
        self.model = model
        # Recibir el client por parámetro permite que los tests usen uno falso (MockTransport).
        self._client = client or httpx.Client(base_url=base_url, timeout=timeout)

    def complete(self, messages: Sequence[Message], max_tokens: int = 1024) -> Completion:
        """TODO (Kata 1): POST /api/chat sin streaming y devuelve un Completion.

        Cuerpo: {"model", "messages": [{"role", "content"}], "stream": False,
                 "options": {"num_predict": max_tokens}}
        Respuesta: message.content (texto), prompt_eval_count y eval_count (tokens),
                   done_reason (motivo de corte).
        Usa post_json() de app.llm.http.
        """
        body = {
            "model": self.model,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
            "stream": False,
            "options": {"num_predict": max_tokens},
        }
        data = post_json(self.name, self._client, "/api/chat", json=body)
        return Completion(
            text=data["message"]["content"],
            provider=self.name,
            model=self.model,
            usage=Usage(
                input_tokens=data.get("prompt_eval_count", 0),
                output_tokens=data.get("eval_count", 0),
            ),
            stop_reason=data.get("done_reason"),
        )

    def stream(self, messages: Sequence[Message], max_tokens: int = 1024) -> Iterator[str]:
        """TODO (Kata 3): igual que complete() pero con "stream": True.

        Ollama responde NDJSON: un objeto JSON por línea. Cada línea trae un pedacito en
        message.content; la última trae "done": true. Usa stream_post() y response.iter_lines(),
        y haz `yield` de cada pedazo que no esté vacío.
        """
        body = {
            "model": self.model,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
            "stream": True,
            "options": {"num_predict": max_tokens},
        }
        with stream_post(self.name, self._client, "/api/chat", json=body) as response:
            for line in response.iter_lines():
                if not line:
                    continue
                data = json.loads(line)
                chunk = data.get("message", {}).get("content", "")
                if chunk:
                    yield chunk
