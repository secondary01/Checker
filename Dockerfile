# =============================================================================
# NexChecker — Render / generic container image for the web app
#
# Render:  set this file as the Dockerfile (repo root, auto-detected)
# Local:   docker build -t nexchecker .
#          docker run -p 8000:8000 -e PORT=8000 nexchecker
#
# INSTALL_BROWSER=0 builds a ~250 MB image without Chromium. Use it on Render's
# 512 MB free instance, where Chromium cannot run anyway; Flipkart, Meesho and
# Myntra keep working. Leave it at 1 on a 2 GB+ instance to enable the
# browser-based platforms.
# =============================================================================
FROM python:3.12-slim

ARG INSTALL_BROWSER=1
ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PLAYWRIGHT_BROWSERS_PATH=/ms-playwright \
    ENVIRONMENT=production \
    HOST=0.0.0.0

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends curl libatomic1 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install -r requirements.txt

# Chromium + its system libraries (skip with --build-arg INSTALL_BROWSER=0)
RUN if [ "$INSTALL_BROWSER" = "1" ]; then \
        playwright install --with-deps chromium && \
        rm -rf /var/lib/apt/lists/*; \
    else \
        echo "Skipping Chromium: browser platforms will stay unavailable"; \
    fi

COPY . .

# Keep runtime state out of the image layer tree
RUN mkdir -p data sessions

EXPOSE 8000

HEALTHCHECK --interval=15s --timeout=10s --start-period=40s --retries=3 \
    CMD curl -fs "http://127.0.0.1:${PORT:-8000}/api/health" || exit 1

# Single worker: the app keeps in-memory history and shares one browser engine.
# Render injects PORT, so bind to it at runtime.
CMD ["sh", "-c", "exec uvicorn api.main:app --host 0.0.0.0 --port ${PORT:-8000} --workers 1"]
