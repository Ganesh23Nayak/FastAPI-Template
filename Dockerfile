# Build stage: install dependencies
FROM python:3.12-slim as builder

WORKDIR /app

# Install build deps if any (e.g. for psycopg2)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir --user -r requirements.txt

# Runtime stage
FROM python:3.12-slim

WORKDIR /app

# Runtime deps for psycopg2
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
    && rm -rf /var/lib/apt/lists/*

# Copy installed packages from builder
COPY --from=builder /root/.local /root/.local
ENV PATH=/root/.local/bin:$PATH

# Copy application (do not copy .env; inject at runtime via App Runner/ECS)
COPY app ./app

# Non-root user (optional, uncomment if required by your org)
# RUN adduser --disabled-password appuser && chown -R appuser /app
# USER appuser

EXPOSE 8000

# Environment is provided at runtime (App Runner / ECS injects .env or env vars)
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
