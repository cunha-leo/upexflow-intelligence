FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PORT=80
WORKDIR /app
RUN pip install --no-cache-dir psycopg[binary]==3.2.6
COPY modules /app/modules
COPY apps/api/main.py /app/main.py
COPY apps/web/index.html /app/index.html
EXPOSE 80
USER 65534
CMD ["python","/app/main.py"]
