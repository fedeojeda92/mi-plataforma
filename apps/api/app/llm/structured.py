"""Structured outputs: get data you can trust (validated by Pydantic) instead of free text."""

import json
import re
from collections.abc import Sequence

from pydantic import BaseModel, ValidationError

from app.llm.base import LLMProvider
from app.llm.errors import StructuredOutputError
from app.llm.types import Message

_FENCE = re.compile(r"```(?:json)?\s*(.*?)```", re.DOTALL)


def extract_json(text: str) -> str:
    """TODO (Kata 4): saca el JSON de una respuesta del modelo.

    Casos a cubrir (mira los tests):
    - JSON limpio -> igual.
    - Dentro de un bloque ```json ... ``` -> lo de adentro.
    - Con texto antes y después -> desde la primera { (o [) hasta la última } (o ]).
    - Sin JSON -> ValueError.
    """
    text = text.strip()

    match = _FENCE.search(text)
    if match:
        return match.group(1).strip()

    starts = [i for i in (text.find("{"), text.find("[")) if i != -1]
    end = max(text.rfind("}"), text.rfind("]"))
    if not starts or end == -1:
        raise ValueError("No JSON found in the model response")

    return text[min(starts) : end + 1]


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
    instructions = (
        "Respond ONLY with a JSON object that matches this JSON Schema, with no extra text:\n"
        + json.dumps(schema.model_json_schema())
    )
    conversation = [Message(role="system", content=instructions), *messages]
    last_error: Exception | None = None

    for _ in range(max_retries + 1):
        completion = provider.complete(conversation, max_tokens=max_tokens)
        try:
            return schema.model_validate_json(extract_json(completion.text))
        except (ValueError, ValidationError) as error:
            last_error = error
            conversation = [
                *conversation,
                Message(role="assistant", content=completion.text),
                Message(
                    role="user",
                    content=f"Your answer was not valid: {error}. Reply again with only the JSON.",
                ),
            ]

    raise StructuredOutputError(max_retries + 1, last_error)
