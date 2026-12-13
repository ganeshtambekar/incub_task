#!/bin/sh
# Container entrypoint: optionally seed demo data, then serve the API.
set -e
if [ "$SEED_ON_START" = "true" ]; then
  python -m app.seed
fi
exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}"
