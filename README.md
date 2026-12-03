# mi-plataforma

AI platform built step by step: a FastAPI backend with Postgres (pgvector) and Redis,
with linting, type checking, tests and CI from day one.

## Requirements

- Python 3.12
- [uv](https://docs.astral.sh/uv/)
- Docker (with Docker Compose)
- make
- [Ollama](https://ollama.com/) with `llama3.2` (`ollama pull llama3.2`)

## Quickstart

```bash
cp .env.example .env   # then edit .env and set your own passwords
make setup             # install dependencies and pre-commit hooks
make up                # start Postgres and Redis
make dev               # run the API at http://localhost:8000
```

Check it works: open http://localhost:8000/health

## Commands

| Command          | Description                                      |
| ---------------- | ------------------------------------------------ |
| `make setup`     | Install dependencies and pre-commit hooks        |
| `make up`        | Start Postgres and Redis (Docker)                |
| `make down`      | Stop the containers                              |
| `make dev`       | Run the API with auto-reload                     |
| `make test`      | Run the tests                                    |
| `make lint`      | Check code style (ruff)                          |
| `make format`    | Auto-fix style and formatting                    |
| `make typecheck` | Check types (mypy)                               |
| `make check`     | Run lint + typecheck + tests (same as CI)        |

## Secrets

- Real values live in `.env`, which is git-ignored. Only `.env.example` (with placeholders) is committed.
- [gitleaks](https://github.com/gitleaks/gitleaks) runs as a pre-commit hook and blocks any commit that contains an API key or password.

## LLM gateway

One entry point (`LLMGateway`) to talk to any model provider, with:

- **Providers:** Ollama (local, free), Gemini and Anthropic, written with plain HTTP.
- **Fallback:** providers are tried in order; if one is down, the next one answers.
- **Retries:** transient errors (429, 5xx, timeouts) are retried with exponential backoff, respecting `Retry-After`.
- **Streaming** and **structured outputs** validated with Pydantic (with self-correction).
- **Cost tracking:** every call records tokens, cost and latency.

Choose the providers in `.env`, in order of preference:

```bash
LLM_PROVIDERS=ollama,gemini
```

Endpoints:

| Method | Path | Description |
|---|---|---|
| `POST` | `/chat` | Full answer with provider, model, usage and cost |
| `POST` | `/chat/stream` | Server-Sent Events: `data: {"delta": "..."}` and `data: [DONE]` |

## Project structure

```
mi-plataforma/
├── apps/
│   └── api/            # FastAPI backend
│       ├── app/        # application code
│       └── tests/      # tests
├── docker-compose.yml  # Postgres + Redis
├── Makefile            # common commands
└── .github/workflows/  # CI
```
