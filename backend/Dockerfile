FROM python:3.13-slim

WORKDIR /app

# git connector runs git
RUN apt-get update && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/*

RUN addgroup --system appgroup && adduser --system --ingroup appgroup appuser

COPY requirements.txt .
# cpu torch first, gpu build is 8 GB more, compose has no gpu
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu \
    && pip install --no-cache-dir -r requirements.txt

COPY app/ app/

RUN mkdir -p /data/chroma /data/logs /data/repos /data/hf && chown -R appuser:appgroup /data

USER appuser

# appuser has no home, models and clones go to the volume
ENV CHROMA_PATH=/data/chroma \
    DB_PATH=/data/devdesk.db \
    LOG_FILE=/data/logs/devdesk.log \
    REPOS_PATH=/data/repos \
    MCP_TOKENS_PATH=/data/mcp_tokens.json \
    HF_HOME=/data/hf

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
