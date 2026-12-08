# calculator

A lightweight calculator built as two small microservices:

```
client ──► gateway (:8080, public) ──► calculator service (internal)
```

| Service | Path | Role |
|---|---|---|
| `gateway` | `services/gateway` | Public API. Validates requests, forwards them to the calculator service, returns 503 if it is down. |
| `calculator` | `services/calculator` | Does the arithmetic. Not exposed to the host. |

Supported operations: `add`, `subtract`, `multiply`, `divide`, `power`, `modulo`.

## Run locally

### With Docker (recommended)

```bash
docker compose up --build
```

The API is then on http://localhost:8080 and interactive docs are on http://localhost:8080/docs.

### Without Docker

```bash
pip install -r requirements-dev.txt
# terminal 1
cd services/calculator && uvicorn app:app --port 8001
# terminal 2
cd services/gateway && uvicorn app:app --port 8080
```

## API

| Method | Endpoint | Example |
|---|---|---|
| POST | `/api/v1/calculate` | `{"operation": "add", "a": 2, "b": 3}` |
| GET | `/api/v1/{operation}?a=&b=` | `/api/v1/divide?a=9&b=2` |
| GET | `/api/v1/operations` | lists supported operations |
| GET | `/health` | gateway status + calculator status |

```bash
curl -X POST localhost:8080/api/v1/calculate \
  -H 'Content-Type: application/json' \
  -d '{"operation": "multiply", "a": 6, "b": 7}'
# {"operation":"multiply","a":6.0,"b":7.0,"result":42.0}

curl 'localhost:8080/api/v1/divide?a=1&b=0'
# 400 {"detail":"Division by zero is not allowed"}
```

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```
