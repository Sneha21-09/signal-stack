# ---- backend ----
FROM python:3.12-slim AS backend
WORKDIR /app
ENV PYTHONUNBUFFERED=1
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/ .
EXPOSE 8000
# Single worker on purpose: the APScheduler instance lives in-process.
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000"]

# ---- frontend build ----
FROM node:22-alpine AS frontend-build
WORKDIR /web
COPY frontend/package.json ./
RUN npm install --no-audit --no-fund
COPY frontend/ .
ARG BACKEND_URL=http://backend:8000
ENV BACKEND_URL=$BACKEND_URL NEXT_TELEMETRY_DISABLED=1
RUN npm run build

# ---- frontend runtime ----
FROM node:22-alpine AS frontend
WORKDIR /web
ENV NODE_ENV=production PORT=3000 HOSTNAME=0.0.0.0
COPY --from=frontend-build /web/.next/standalone ./
COPY --from=frontend-build /web/.next/static ./.next/static
COPY --from=frontend-build /web/public ./public
EXPOSE 3000
CMD ["node", "server.js"]
