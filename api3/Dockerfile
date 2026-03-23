FROM python:3.13-alpine

WORKDIR /app

RUN adduser -D appuser

COPY src/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src/ .

USER appuser

HEALTHCHECK --interval=10s --timeout=5s --retries=5 \
    CMD wget -qO- http://localhost:8002/health || exit 1

EXPOSE 8002

CMD ["python", "main.py"]
