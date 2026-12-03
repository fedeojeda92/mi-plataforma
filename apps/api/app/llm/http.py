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
    raise NotImplementedError("Kata 2: implementa to_provider_error")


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
    response = client.post(url, json=json, headers=headers)
    if response.is_error:
        raise ProviderError(provider, f"HTTP {response.status_code}")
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
    raise NotImplementedError("Kata 3: implementa stream_post")
    yield  # hace que esta función sea un generador; bórralo cuando la implementes
