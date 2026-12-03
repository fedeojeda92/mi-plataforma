"""HTTP helpers shared by the providers: one place to translate failures into ProviderError.

Kata 2 (errores) y Rómpelo. Lee la sección "Errores que se reintentan" de la guía.
"""

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

import httpx

from app.llm.errors import ProviderError, RateLimitError  # noqa: F401  (los vas a usar)


def to_provider_error(provider: str, response: httpx.Response) -> ProviderError:
    """Convierte una respuesta HTTP de error en un ProviderError.

    TODO (Kata 2):
    - 429 -> RateLimitError, leyendo el header Retry-After (segundos) si viene.
    - 5xx (500, 502, 503, 529...) y 408/409 -> retryable=True.
    - El resto de los 4xx (400, 401, 404...) -> retryable=False.
    - Guarda el status_code en el error.
    """
    status = response.status_code
    message = f"HTTP {status}: {response.text[:200]}"

    if status == 429:
        header = response.headers.get("retry-after")
        retry_after = float(header) if header else None
        return RateLimitError(provider, message, retry_after=retry_after)

    retryable = status >= 500 or status in {408, 409}
    return ProviderError(provider, message, status_code=status, retryable=retryable)


def post_json(
    provider: str,
    client: httpx.Client,
    url: str,
    *,
    json: dict[str, Any],
    headers: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Hace un POST con JSON y devuelve el JSON de la respuesta.

    TODO (Kata 1):
    - Haz el POST con client.post(...).
    - Si la respuesta es un error (response.is_error), lanza to_provider_error(...).
    - Devuelve response.json().

    TODO (Rómpelo):
    - httpx.TimeoutException y httpx.TransportError -> ProviderError(retryable=True).
    """

    try:
        response = client.post(url, json=json, headers=headers)
    except httpx.TransportError as exc:
        raise ProviderError(provider, f"Connection failed: {exc}", retryable=True) from exc

    if response.is_error:
        raise to_provider_error(provider, response)
    data: dict[str, Any] = response.json()
    return data


@contextmanager
def stream_post(
    provider: str,
    client: httpx.Client,
    url: str,
    *,
    json: dict[str, Any],
    headers: dict[str, str] | None = None,
) -> Iterator[httpx.Response]:
    """Como post_json, pero deja la conexión abierta para leer la respuesta de a líneas.

    TODO (Kata 3):
    - Usa `with client.stream("POST", url, ...) as response:`
    - Si es un error: llama a response.read() (para tener el cuerpo) y lanza to_provider_error.
    - Si no: `yield response`.
    - Igual que post_json, convierte timeouts y errores de conexión en ProviderError.
    """

    try:
        with client.stream("POST", url, json=json, headers=headers) as response:
            if response.is_error:
                response.read()
                raise to_provider_error(provider, response)
            yield response
    except httpx.TransportError as exc:
        raise ProviderError(provider, f"Connection failed: {exc}", retryable=True) from exc
