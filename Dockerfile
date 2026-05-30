ARG VERSION=dev

FROM python:3.11-slim AS builder
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

FROM python:3.11-slim
ARG VERSION
LABEL version="${VERSION}" org.opencontainers.image.source="https://github.com/pranjalcode19/devops-mcp-server"

WORKDIR /app
RUN addgroup --system appgroup && adduser --system --ingroup appgroup appuser
COPY --from=builder /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
COPY --from=builder /usr/local/bin/mcp /usr/local/bin/mcp
COPY server.py .
RUN mkdir -p vectordb && chown -R appuser:appgroup /app
USER appuser

ENV CHROMA_PATH=/app/vectordb

CMD ["python3", "server.py"]
