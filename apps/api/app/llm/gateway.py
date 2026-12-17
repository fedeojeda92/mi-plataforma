"""The LLM gateway: one entry point for the whole platform.

Responsibilities:
- try providers in order (fallback) when one fails,
- retry transient errors with exponential backoff (respecting Retry-After),
- record every call (provider, tokens, cost, latency) for observability.
"""

import time
from collections import deque
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass

from app.llm.base import LLMProvider
from app.llm.errors import AllProvidersFailedError, ProviderError, RateLimitError
from app.llm.pricing import estimate_cost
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
        max_records: int = 1000,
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
        self.records: deque[CallRecord] = deque(maxlen=max_records)
        self._total_cost = 0.0

    @property
    def total_cost(self) -> float:
        """TODO (Kata 5): suma de cost_usd de todos los records."""
        return self._total_cost

    def _wait(self, error: ProviderError, attempt: int) -> float:
        if isinstance(error, RateLimitError) and error.retry_after is not None:
            wait = error.retry_after
        else:
            wait = self.backoff_base * 2**attempt
        return min(wait, self.max_backoff)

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
        errors: list[ProviderError] = []
        for provider in self.providers:
            for attempt in range(self.max_retries + 1):
                start = self._clock()
                try:
                    completion = provider.complete(messages, max_tokens=max_tokens)
                except ProviderError as error:
                    errors.append(error)
                    self.records.append(
                        CallRecord(
                            provider=provider.name,
                            model=provider.model,
                            ok=False,
                            latency_ms=(self._clock() - start) * 1000,
                            error=str(error),
                        )
                    )
                    last_attempt = attempt == self.max_retries
                    if not error.retryable or last_attempt:
                        break
                    self._sleep(self._wait(error, attempt))
                    continue

                cost = estimate_cost(provider.name, completion.model, completion.usage)
                self._total_cost += cost
                self.records.append(
                    CallRecord(
                        provider=provider.name,
                        model=completion.model,
                        ok=True,
                        latency_ms=(self._clock() - start) * 1000,
                        usage=completion.usage,
                        cost_usd=cost,
                    )
                )
                return completion.model_copy(update={"cost_usd": cost})

        raise AllProvidersFailedError(errors)

    def stream(self, messages: Sequence[Message], max_tokens: int = 1024) -> Iterator[str]:
        """TODO (Kata 5): devuelve el stream del primer proveedor que empiece a responder.

        El respaldo solo vale ANTES del primer pedazo: pide el primero con next(...);
        si falla con ProviderError, prueba el siguiente proveedor. Si funciona, haz yield
        de ese pedazo y del resto. Si todos fallan: AllProvidersFailedError.
        """
        errors: list[ProviderError] = []
        for provider in self.providers:
            chunks = provider.stream(messages, max_tokens=max_tokens)
            try:
                first = next(chunks)
            except StopIteration:
                return
            except ProviderError as error:
                errors.append(error)
                continue
            yield first
            yield from chunks
            return
        raise AllProvidersFailedError(errors)
