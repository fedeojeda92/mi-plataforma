"""Chat endpoints: the platform's entry point to the LLM gateway."""

import json
import logging
from collections.abc import Iterator
from functools import lru_cache
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app.config import get_settings
from app.llm.errors import AllProvidersFailedError, LLMError
from app.llm.factory import build_gateway
from app.llm.gateway import LLMGateway
from app.llm.types import Message, Usage

logger = logging.getLogger(__name__)
router = APIRouter(tags=["chat"])


@lru_cache
def get_gateway() -> LLMGateway:
    return build_gateway(get_settings())


GatewayDep = Annotated[LLMGateway, Depends(get_gateway)]


class ChatRequest(BaseModel):
    messages: list[Message] = Field(min_length=1)
    max_tokens: int = Field(default=1024, ge=1, le=8192)


class ChatResponse(BaseModel):
    text: str
    provider: str
    model: str
    usage: Usage
    cost_usd: float


@router.post("/chat")
def chat(request: ChatRequest, gateway: GatewayDep) -> ChatResponse:
    try:
        completion = gateway.complete(request.messages, max_tokens=request.max_tokens)
    except AllProvidersFailedError:
        logger.exception("All LLM providers failed")
        raise HTTPException(
            status_code=503, detail="The AI service is not available right now. Try again later."
        ) from None
    return ChatResponse(
        text=completion.text,
        provider=completion.provider,
        model=completion.model,
        usage=completion.usage,
        cost_usd=completion.cost_usd,
    )


@router.post("/chat/stream")
def chat_stream(request: ChatRequest, gateway: GatewayDep) -> StreamingResponse:
    def events() -> Iterator[str]:
        try:
            for chunk in gateway.stream(request.messages, max_tokens=request.max_tokens):
                yield f"data: {json.dumps({'delta': chunk})}\n\n"
        except LLMError:
            logger.exception("LLM stream failed")
            error = {"error": "The AI service is not available right now."}
            yield f"data: {json.dumps(error)}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(events(), media_type="text/event-stream")
