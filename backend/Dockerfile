FROM python:3.12-slim

WORKDIR /app

RUN addgroup --system appgroup && adduser --system --ingroup appgroup appuser

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app/ app/

RUN mkdir -p /data/chroma /data/logs && chown -R appuser:appgroup /data

USER appuser

ENV CHROMA_PATH=/data/chroma \
    DB_PATH=/data/devdesk.db \
    LOG_FILE=/data/logs/devdesk.log

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
