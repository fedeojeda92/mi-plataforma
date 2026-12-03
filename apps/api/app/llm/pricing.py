"""Cost estimation per call.

Prices are USD per million tokens. They change often: check the official pricing
pages before trusting these numbers, and keep this table in one place.
"""

from dataclasses import dataclass

from app.llm.types import Usage


@dataclass(frozen=True)
class Price:
    input_per_mtok: float
    output_per_mtok: float


# TODO (Kata 5): completa la tabla con los precios oficiales de Anthropic
# (claude-haiku-5-5, claude-sonnet-5-5 y claude-opus-5-5). Verifícalos en la página de precios.
PRICES: dict[str, Price] = {}

# Local models cost nothing per token (you pay with your own hardware).
FREE_PROVIDERS = {"ollama", "fake"}


def estimate_cost(provider: str, model: str, usage: Usage) -> float:
    """TODO (Kata 5): costo en USD = tokens * precio por millón / 1.000.000 (entrada + salida).

    Proveedores gratis o modelos que no están en la tabla -> 0.0.
    """
    raise NotImplementedError("Kata 5: implementa estimate_cost")
