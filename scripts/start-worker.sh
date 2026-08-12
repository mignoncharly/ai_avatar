#!/usr/bin/env bash
set -euo pipefail

QUEUE="${1:-default}"
case "$QUEUE" in
  default) CONCURRENCY="${WORKER_DEFAULT_CONCURRENCY:-2}" ;;
  avatar) CONCURRENCY="${WORKER_AVATAR_CONCURRENCY:-1}" ;;
  voice) CONCURRENCY="${WORKER_VOICE_CONCURRENCY:-1}" ;;
  video) CONCURRENCY="${WORKER_VIDEO_CONCURRENCY:-1}" ;;
  billing) CONCURRENCY="${WORKER_BILLING_CONCURRENCY:-1}" ;;
  maintenance) CONCURRENCY="${WORKER_MAINTENANCE_CONCURRENCY:-1}" ;;
  webhooks) CONCURRENCY="${WORKER_WEBHOOK_CONCURRENCY:-1}" ;;
  *) echo "Unknown queue: $QUEUE" >&2; exit 1 ;;
esac

cd "$(dirname "$0")/../backend"
PYTHON_BIN="${PYTHON_BIN:-./.venv/bin/python}"
if [[ ! -x "$PYTHON_BIN" ]]; then
  PYTHON_BIN="python"
fi
"$PYTHON_BIN" -m celery -A app.core.celery_app.celery_app worker --loglevel=INFO --queues="$QUEUE" --concurrency="$CONCURRENCY"
