"""The LLM gateway: one entry point for the whole platform.

Responsibilities:
- try providers in order (fallback) when one fails,
- retry transient errors with exponential backoff (respecting Retry-After),
- record every call (provider, tokens, cost, latency) for observability.
"""

import time
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass

from app.llm.base import LLMProvider
from app.llm.types import Completion, Message, Usage


@dataclass(frozen=True)
class CallRecord:
    provider: str
    model: str
    ok: bool
    latency_ms: float
    usage: Usage = Usage()
    cost_usd: float = 0.0
    error: str | None = None


class LLMGateway:
    def __init__(
        self,
        providers: Sequence[LLMProvider],
        *,
        max_retries: int = 2,
        backoff_base: float = 0.5,
        max_backoff: float = 30.0,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.perf_counter,
    ) -> None:
        # `sleep` y `clock` se reciben por parámetro para que los tests no esperen de verdad.
        if not providers:
            raise ValueError("LLMGateway needs at least one provider")
        self.providers = list(providers)
        self.max_retries = max_retries
        self.backoff_base = backoff_base
        self.max_backoff = max_backoff
        self._sleep = sleep
        self._clock = clock
        self.records: list[CallRecord] = []

    @property
    def total_cost(self) -> float:
        """TODO (Kata 5): suma de cost_usd de todos los records."""
        raise NotImplementedError("Kata 5")

    def complete(self, messages: Sequence[Message], max_tokens: int = 1024) -> Completion:
        """TODO (Kata 5):

        Para cada proveedor, en orden:
          - Intenta hasta 1 + max_retries veces.
          - Si funciona: calcula el costo (estimate_cost), registra un CallRecord ok
            y devuelve el Completion con cost_usd completo (completion.model_copy(update=...)).
          - Si lanza ProviderError: registra el fallo.
              · Si NO es retryable, o ya no quedan reintentos -> pasa al siguiente proveedor.
              · Si es retryable -> espera y reintenta. La espera es:
                  RateLimitError con retry_after -> retry_after
                  si no -> backoff_base * 2**intento
                y nunca más que max_backoff.
        Si ninguno funcionó: AllProvidersFailedError con la lista de errores.
        """
        raise NotImplementedError("Kata 5: implementa LLMGateway.complete")

    def stream(self, messages: Sequence[Message], max_tokens: int = 1024) -> Iterator[str]:
        """TODO (Kata 5): devuelve el stream del primer proveedor que empiece a responder.

        El respaldo solo vale ANTES del primer pedazo: pide el primero con next(...);
        si falla con ProviderError, prueba el siguiente proveedor. Si funciona, haz yield
        de ese pedazo y del resto. Si todos fallan: AllProvidersFailedError.
        """
        raise NotImplementedError("Kata 5: implementa LLMGateway.stream")
