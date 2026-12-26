# Stage 1: Build Swiss-industrial React SPA
FROM node:22-alpine AS frontend-builder
WORKDIR /build/frontend
COPY frontend/package.json frontend/package-lock.json* ./
RUN if [ -f package-lock.json ]; then npm ci; else npm install; fi
COPY frontend/ ./
RUN npx tsc --noEmit && npm run build

# Stage 2: Lightweight CPU-only Python runtime (FastAPI + FastMCP + PDF engine)
FROM python:3.11-slim AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8080 \
    HOST=0.0.0.0 \
    MAINT_PARSER_BACKEND=auto

WORKDIR /app

RUN pip install --no-cache-dir --upgrade pip
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/ ./backend/
COPY scripts/ ./scripts/
COPY evals/ ./evals/
COPY --from=frontend-builder /build/frontend/dist ./frontend/dist

# Generate deterministic non-confidential seed PDFs and eval report at build time
RUN python scripts/generate_seed_manuals.py && python evals/run_evals.py

# Run as non-root user for container hardening
RUN useradd --create-home --uid 10001 appuser && chown -R appuser:appuser /app
USER appuser

EXPOSE 8080
CMD ["sh", "-c", "uvicorn backend.app.main:app --host 0.0.0.0 --port ${PORT:-8080}"]
