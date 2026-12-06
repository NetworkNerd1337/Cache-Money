#!/usr/bin/env bash
# Start the ShelfLife catalog API on 127.0.0.1:8000, outside Docker.
# Run this from the repo root, after Lab 00 created the virtualenv.
# With no REDIS_URL set the API runs on the in-memory cache
# stand-in; the full stack — real Redis — comes from
# `docker compose up -d`. See Lab 00.
set -euo pipefail
cd "$(dirname "$0")"

if [ ! -d .venv ]; then
  echo "No .venv found. Do Lab 00 first: python3 -m venv .venv && .venv/bin/pip install -r requirements.txt" >&2
  exit 1
fi

.venv/bin/python -m uvicorn shelflife.api:app --host 127.0.0.1 --port 8000
