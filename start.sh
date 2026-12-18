#!/bin/sh
set -eu
cd "$(dirname "$0")"
docker compose version
chmod 644 monitoring/*.yml
if [ ! -e .env ]; then
 umask 077
 sed "s/^DB_PASSWORD=$/DB_PASSWORD=$(openssl rand -hex 24)/" .env.example > .env
fi
docker compose up --build --wait
curl -fsS http://127.0.0.1:8000/health
echo ' Sentinel: http://127.0.0.1:8000'
