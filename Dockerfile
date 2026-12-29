FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd -m demo && mkdir /data && chown demo /data
COPY manage.py .
COPY board board
USER demo
ENV PYTHONDONTWRITEBYTECODE=1 DB_PATH=/data/notes.db REDIS_URL=redis://redis:6379/0
