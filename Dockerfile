# =============================================================================
# Multi-stage Dockerfile for CCMS FastAPI backend
# =============================================================================

# ---- Builder stage ----
FROM python:3.11-slim AS builder

WORKDIR /app

# All dependencies ship prebuilt wheels for Python 3.11, so no compiler is needed.

COPY requirements.txt .

# Install deps into a target dir for easy copy (or use --user)
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

# ---- Runtime stage ----
FROM python:3.11-slim AS runtime

WORKDIR /app

# Create non-root user for security
RUN groupadd -r appuser && useradd -r -g appuser appuser

# Copy installed packages from builder
COPY --from=builder /install /usr/local

# Copy application code (respect .dockerignore)
COPY . .

# Ensure runtime dirs exist (will be volumes in compose for uploads/models)
RUN mkdir -p /app/uploads /app/app/ml/models && \
    chown -R appuser:appuser /app

# Drop privileges
USER appuser

EXPOSE 8000

# Production uvicorn: no --reload. One worker by default because each worker runs
# the background scheduler; raise WEB_CONCURRENCY only together with
# SCHEDULER_ENABLED=false on extra instances.
CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers ${WEB_CONCURRENCY:-1}"]
