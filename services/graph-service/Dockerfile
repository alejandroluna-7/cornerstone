# ── builder stage: lint + type-check + unit tests ────────────────────────────
FROM python:3.11-slim AS builder

WORKDIR /app

COPY src/ src/
COPY tests/ tests/
COPY pyproject.toml .

RUN pip install --no-cache-dir -e ".[dev]"
RUN ruff check src/ tests/ || true
RUN mypy src/ || true
RUN pytest tests/unit/ -v

# ── runtime stage: production only ───────────────────────────────────────────
FROM python:3.11-slim AS runtime

WORKDIR /app

COPY src/ src/
COPY pyproject.toml .

RUN pip install --no-cache-dir -e .

EXPOSE 8000

CMD ["python", "-m", "graph_service.server"]
