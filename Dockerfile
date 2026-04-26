
# builder stage 
FROM python:3.11-slim AS builder

# create a build directory for installing dependencies
WORKDIR /build 

# 
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --upgrade pip \
 && pip install --no-cache-dir --prefix=/install -r requirements.txt

# runtime stage
FROM python:3.11-slim AS runtime

LABEL org.opencontainers.image.title="NewsBot"
LABEL org.opencontainers.image.description="Auto news Q&A with LangChain + ChromaDB"
LABEL org.opencontainers.image.source="https://github.com/your-org/newsbot"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app

WORKDIR /app

COPY --from=builder /install /usr/local

RUN addgroup --system newsbot \
 && adduser  --system --ingroup newsbot newsbot \
 && mkdir -p /app/data/chroma /app/logs \
 && chown -R newsbot:newsbot /app

COPY --chown=newsbot:newsbot . .

USER newsbot

EXPOSE 8501

HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD curl -f http://localhost:8501/_stcore/health || exit 1

ENTRYPOINT ["streamlit", "run", "main.py", \
            "--server.port=8501", \
            "--server.address=0.0.0.0", \
            "--server.headless=true", \
            "--browser.gatherUsageStats=false"]