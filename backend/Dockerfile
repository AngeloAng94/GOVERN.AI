FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PORT=8001 \
    WEB_CONCURRENCY=1

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .

RUN addgroup --system appgroup && adduser --system --ingroup appgroup appuser
USER appuser

EXPOSE 8001
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s \
  CMD python -c "import os,urllib.request; urllib.request.urlopen('http://127.0.0.1:%s/health' % os.environ.get('PORT','8001'), timeout=4)" || exit 1

# PORT and WEB_CONCURRENCY come from the environment (Render sets PORT).
# Proxy headers: the app runs behind Render's proxy / nginx, so client IP and
# scheme (for the Secure cookie flag) are taken from X-Forwarded-*.
CMD ["sh", "-c", "exec uvicorn server:app --host 0.0.0.0 --port \"$PORT\" --workers \"$WEB_CONCURRENCY\" --proxy-headers --forwarded-allow-ips='*' --no-server-header"]
