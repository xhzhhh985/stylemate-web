FROM node:22-bookworm-slim AS frontend
WORKDIR /build
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.10-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 APP_ENV=production \
    DATABASE_URL=sqlite:////data/stylemate.db STYLEMATE_UPLOAD_DIR=/data/uploads
WORKDIR /srv/backend
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt && \
    useradd -u 10001 -M stylemate && mkdir -p /data/uploads && chown -R stylemate /data
COPY backend/app ./app
COPY backend/migrations ./migrations
COPY backend/alembic.ini backend/backup.py ./
COPY --from=frontend /build/dist /srv/frontend/dist
USER stylemate
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=30s CMD python -c "from urllib.request import urlopen; urlopen('http://127.0.0.1:8000/api/v1/ready', timeout=4)"
CMD ["sh", "-ec", "python -c 'import app.site' && python -m alembic upgrade head && exec uvicorn app.site:app --host 0.0.0.0 --port 8000"]
