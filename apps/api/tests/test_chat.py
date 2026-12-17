"""Tests for the LLM gateway wiring and the /chat endpoints."""

import json
from collections.abc import Callable, Iterator

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.llm.errors import ProviderError
from app.llm.factory import build_gateway
from app.llm.fake import FakeProvider
from app.llm.gateway import LLMGateway
from app.llm.providers.gemini import GeminiProvider
from app.main import app
from app.routes.chat import get_gateway

HELLO = {"messages": [{"role": "user", "content": "Hi"}]}
ClientFactory = Callable[..., TestClient]


@pytest.fixture
def client_with() -> Iterator[ClientFactory]:
    def _make(*providers: FakeProvider) -> TestClient:
        gateway = LLMGateway(list(providers), sleep=lambda _: None)
        app.dependency_overrides[get_gateway] = lambda: gateway
        return TestClient(app)

    yield _make
    app.dependency_overrides.clear()


def test_chat_returns_the_model_answer(client_with: ClientFactory) -> None:
    client = client_with(FakeProvider(["Hello!"]))

    response = client.post("/chat", json=HELLO)

    assert response.status_code == 200
    assert response.json()["text"] == "Hello!"


def test_chat_falls_back_to_the_next_provider(client_with: ClientFactory) -> None:
    down = FakeProvider([ProviderError("fake", "503", retryable=True)])
    backup = FakeProvider(["From the backup"], model="backup-model")
    client = client_with(down, backup)

    response = client.post("/chat", json=HELLO)

    assert response.status_code == 200
    assert response.json()["model"] == "backup-model"


def test_chat_stream_sends_chunks_and_done(client_with: ClientFactory) -> None:
    client = client_with(FakeProvider(["Hello there"]))

    with client.stream("POST", "/chat/stream", json=HELLO) as response:
        lines = [line for line in response.iter_lines() if line.startswith("data:")]

    assert lines[-1] == "data: [DONE]"
    assert "".join(json.loads(line[5:])["delta"] for line in lines[:-1]) == "Hello there"


def test_build_gateway_creates_a_gemini_provider() -> None:
    settings = Settings(llm_providers="gemini", gemini_api_key="test-key", _env_file=None)  # type: ignore[call-arg]
    gateway = build_gateway(settings)
    assert isinstance(gateway.providers[0], GeminiProvider)


def test_chat_returns_503_without_leaking_errors(client_with: ClientFactory) -> None:
    secret = "secret-internal-detail"
    down = FakeProvider([ProviderError("fake", secret, retryable=False)])
    client = client_with(down)

    response = client.post("/chat", json=HELLO)

    assert response.status_code == 503
    assert secret not in response.text
