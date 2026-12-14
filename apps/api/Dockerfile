FROM python:3.13-slim
WORKDIR /app
RUN pip install --no-cache-dir psycopg[binary]==3.2.6
COPY apps/api/main.py /app/main.py
EXPOSE 18080
CMD ["python","/app/main.py"]
