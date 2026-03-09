# ============================================================
# STAGE 1: Builder
# Install all deps here — build tools stay in this stage only
# ============================================================
FROM python:3.11-slim AS builder

WORKDIR /build

# Build tools needed only during install
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copy and install dependencies into a prefix folder
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir \
        --extra-index-url https://download.pytorch.org/whl/cpu \
        -r requirements.txt \
        --target=/build/packages

# ============================================================
# STAGE 2: Final Runtime Image
# Only runtime libs — no build tools, no frontend, no bloat
# ============================================================
FROM python:3.11-slim

WORKDIR /app

# Runtime-only system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1 \
    libglib2.0-0 \
    libgomp1 \
    libgthread-2.0-0 \
    libsm6 \
    libxext6 \
    libxrender1 \
    libfontconfig1 \
    poppler-utils \
    && rm -rf /var/lib/apt/lists/*

# Copy installed packages from builder stage
COPY --from=builder /build/packages /usr/local/lib/python3.11/site-packages

# Copy app code only
COPY main.py .

# Create temp directory for PDF processing
RUN mkdir -p /tmp/docling && chmod 777 /tmp/docling

EXPOSE 8000

# NOTE: No health check intentionally
# Docling models take 2-3 min to load on cold start
# Azure Container Apps has its own health monitoring

CMD ["python", "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]