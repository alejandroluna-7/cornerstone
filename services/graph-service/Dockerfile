FROM python:3.11-slim

WORKDIR /app

COPY src/ src/
COPY pyproject.toml .

RUN pip install --no-cache-dir -e .

EXPOSE 8000

CMD ["python", "-m", "graph_service.server"]
