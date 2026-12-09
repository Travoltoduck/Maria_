FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app
COPY pyproject.toml ./
COPY bot ./bot
RUN pip install . \
    && adduser --disabled-password --gecos "" app \
    && mkdir -p /app/data \
    && chown -R app:app /app

USER app
CMD ["python", "-m", "bot"]
