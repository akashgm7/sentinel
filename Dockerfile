FROM node:24-slim AS ui
WORKDIR /ui
COPY frontend/package*.json ./
RUN --mount=type=secret,id=trust if [ -f /run/secrets/trust ]; then export NODE_EXTRA_CA_CERTS=/run/secrets/trust; fi; npm ci
COPY frontend/ .
RUN npm run build
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN --mount=type=secret,id=trust if [ -f /run/secrets/trust ]; then export PIP_CERT=/run/secrets/trust; fi; pip install --no-cache-dir -r requirements.txt
COPY --chown=10001:10001 backend backend
COPY --chown=10001:10001 benchmarks benchmarks
COPY --chown=10001:10001 --from=ui /ui/dist frontend/dist
USER 10001
CMD ["uvicorn","backend.main:app","--host","0.0.0.0","--port","8000"]
