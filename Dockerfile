FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    MAPA_DASHBOARD_HOST=0.0.0.0 \
    MAPA_DASHBOARD_PORT=8080

WORKDIR /app

COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir --disable-pip-version-check -r /app/requirements.txt \
    && useradd --system --uid 10001 --home-dir /app --shell /usr/sbin/nologin intelligence \
    && mkdir -p /app/data /run/secrets \
    && chown -R intelligence:intelligence /app

COPY --chown=intelligence:intelligence dashboard/ /app/

USER 10001:10001
EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=3s --start-period=15s --retries=3 \
  CMD python -c "from urllib.request import urlopen; urlopen('http://127.0.0.1:8080/healthz', timeout=2).read()" || exit 1

CMD ["python", "server.py"]
