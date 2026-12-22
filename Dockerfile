# MARGIN AI: website and API in one container. PostgreSQL and the language model run next to it (see docker-compose.yml).
FROM node:22-slim AS web
WORKDIR /web
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
ENV MARGIN_STANDALONE=1 NEXT_TELEMETRY_DISABLED=1
RUN npx next build

FROM python:3.13-slim
RUN apt-get update && apt-get install -y --no-install-recommends tesseract-ocr tini && rm -rf /var/lib/apt/lists/*
WORKDIR /app/backend
COPY backend/requirements.txt backend/requirements.lock ./
# chromadb and pytest are for development on SQLite; production keeps vectors in PostgreSQL
RUN grep -vE '^(chromadb|pytest)' requirements.txt > /tmp/req.txt && pip install --no-cache-dir -r /tmp/req.txt -c requirements.lock
COPY --from=web /usr/local/bin/node /usr/local/bin/node
COPY backend/alembic.ini ./
COPY backend/alembic ./alembic
COPY backend/app ./app
# Python translates its files before it runs them. Done once here, not at every start: half its own library comes untranslated, and a small server feels it.
RUN python -m compileall -q -x 'site-packages|/test/' /usr/local/lib/python3.13 app alembic
COPY --from=web /web/.next/standalone /app/web
COPY --from=web /web/.next/static /app/web/.next/static
COPY --from=web /web/public /app/web/public
COPY deploy/start-container.sh /app/start.sh
RUN useradd --create-home margin && mkdir -p /app/backend/data && chown margin /app/backend/data
USER margin
ENV MARGIN_ENV=production PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PORT=3000 FORWARDED_ALLOW_IPS="127.0.0.1,::1,10.0.0.0/8,172.16.0.0/12,192.168.0.0/16"
EXPOSE 3000
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s CMD python -c "import os,urllib.request as u; u.urlopen(f'http://127.0.0.1:{os.environ[\"PORT\"]}/api/live', timeout=8)"
ENTRYPOINT ["tini", "--", "/app/start.sh"]
