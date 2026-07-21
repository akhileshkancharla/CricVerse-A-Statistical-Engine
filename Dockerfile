FROM python:3.12-slim AS runtime

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN useradd --create-home --uid 10001 cricverse
COPY pyproject.toml README.md alembic.ini ./
COPY backend ./backend
RUN pip install --no-cache-dir .
USER cricverse
EXPOSE 8000
CMD ["sh", "-c", "uvicorn backend.gateway.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
