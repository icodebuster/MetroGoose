# MetroGoose API image. Build context: backend/
FROM python:3.13-slim

# poppler-utils provides pdftotext, which the receipt and statement parsers rely on
RUN apt-get update && apt-get install -y --no-install-recommends poppler-utils && rm -rf /var/lib/apt/lists/*

WORKDIR /srv
COPY pyproject.toml ./
RUN pip install --no-cache-dir uv && uv pip install --system --no-cache -r pyproject.toml
COPY alembic.ini ./
COPY alembic ./alembic
COPY app ./app

ENV PYTHONUNBUFFERED=1
EXPOSE 8000
# apply migrations, add any missing reference data, then serve
CMD ["sh", "-c", "python -m app.cli migrate && python -m app.cli seed && uvicorn app.main:app --host 0.0.0.0 --port 8000"]
