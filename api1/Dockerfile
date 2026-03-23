# 1. Use a pinned, small base image (never use :latest)
FROM python:3.11-slim

# 2. Set working directory
WORKDIR /app

# 3. Create a non-root user for security (don't run as root)
RUN useradd -m -u 1000 apiuser
USER apiuser

# 4. Copy and install dependencies
COPY --chown=apiuser:apiuser src/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 5. Copy source code
COPY --chown=apiuser:apiuser src/ .

# 6. Expose port for the API
EXPOSE 8000

# 7. Healthcheck to ensure the API is responding
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')" || exit 1

# 8. Start the service
CMD ["python", "main.py"]
