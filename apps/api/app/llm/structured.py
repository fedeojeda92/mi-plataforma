"""Structured outputs: get data you can trust (validated by Pydantic) instead of free text."""

from collections.abc import Sequence

from pydantic import BaseModel

from app.llm.base import LLMProvider
from app.llm.types import Message


def extract_json(text: str) -> str:
    """TODO (Kata 4): saca el JSON de una respuesta del modelo.

    Casos a cubrir (mira los tests):
    - JSON limpio -> igual.
    - Dentro de un bloque ```json ... ``` -> lo de adentro.
    - Con texto antes y después -> desde la primera { (o [) hasta la última } (o ]).
    - Sin JSON -> ValueError.
    """
    raise NotImplementedError("Kata 4: implementa extract_json")


def complete_structured[T: BaseModel](
    provider: LLMProvider,
    messages: Sequence[Message],
    schema: type[T],
    *,
    max_retries: int = 2,
    max_tokens: int = 1024,
) -> T:
    """TODO (Kata 4): pide JSON, valídalo con Pydantic y, si falla, pide que se corrija.

    1. Agrega un mensaje system con la instrucción y schema.model_json_schema().
    2. Llama al proveedor, extrae el JSON y valida con schema.model_validate_json(...).
    3. Si falla (ValueError o ValidationError): agrega la respuesta del modelo (assistant)
       y un mensaje user con el error, y vuelve a intentar.
    4. Después de max_retries reintentos, lanza StructuredOutputError.
    """
    raise NotImplementedError("Kata 4: implementa complete_structured")
