FROM python:3.14-slim
WORKDIR /app
COPY backend/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt gunicorn dj-database-url psycopg[binary]
COPY backend /app
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000"]
