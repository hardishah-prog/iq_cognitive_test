# IQ Cognitive Test Backend

Production-ready FastAPI backend for generating and evaluating fixed-format IQ cognitive tests using Groq LLM, PostgreSQL, Redis, and RQ.

## Run with Docker

```bash
cp .env.example .env
docker compose up --build
```

## Apply migrations

```bash
docker compose run --rm api alembic upgrade head
```

## Start worker

Worker is started by docker-compose service `worker`.

## API

- `POST /generate-test`
- `GET /test/{test_id}`
- `POST /submit-test`
- `GET /health`
