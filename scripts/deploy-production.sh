#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"

DEPLOY_DIR="${DEPLOY_DIR:-/opt/ai-avatar-pipeline}"
BACKUP_DIR="${BACKUP_DIR:-/opt/ai-avatar-pipeline-backups}"
APP_USER="${APP_USER:-avatarapp}"
APP_GROUP="${APP_GROUP:-avatarapp}"
BACKEND_ENV_FILE="${BACKEND_ENV_FILE:-/etc/ai-avatar-pipeline/backend.env}"
BACKEND_HEALTH_URL="${BACKEND_HEALTH_URL:-https://api-itsme-avatar.docufisc.de/api/v1/health}"
BACKEND_STARTUP_URL="${BACKEND_STARTUP_URL:-https://api-itsme-avatar.docufisc.de/api/v1/startup-checks}"
FRONTEND_HEALTH_URL="${FRONTEND_HEALTH_URL:-https://itsme-avatar.docufisc.de/fr}"

WORKER_SERVICES=(
  ai-avatar-worker@default
  ai-avatar-worker@avatar
  ai-avatar-worker@voice
  ai-avatar-worker@video
  ai-avatar-worker@billing
  ai-avatar-worker@maintenance
  ai-avatar-worker@webhooks
)

require_command() {
  if ! command -v "$1" >/dev/null 2>&1; then
    echo "Missing required command: $1" >&2
    exit 1
  fi
}

load_env_file() {
  local env_file="$1"
  local line key value

  if ! sudo test -f "${env_file}"; then
    echo "Missing backend environment file: ${env_file}" >&2
    exit 1
  fi

  while IFS= read -r line || [[ -n "${line}" ]]; do
    line="${line%$'\r'}"
    [[ -z "${line}" || "${line}" == \#* ]] && continue
    [[ "${line}" == export\ * ]] && line="${line#export }"
    [[ "${line}" != *=* ]] && continue

    key="${line%%=*}"
    value="${line#*=}"

    if [[ ! "${key}" =~ ^[A-Za-z_][A-Za-z0-9_]*$ ]]; then
      continue
    fi

    if [[ ( "${value}" == \"*\" && "${value}" == *\" ) || ( "${value}" == \'*\' && "${value}" == *\' ) ]]; then
      value="${value:1:${#value}-2}"
    fi

    export "${key}=${value}"
  done < <(
    if [[ -r "${env_file}" ]]; then
      cat "${env_file}"
    else
      sudo cat "${env_file}"
    fi
  )
}

run_as_app() {
  sudo -H -u "${APP_USER}" "$@"
}

echo "Deploying ItsMe from ${REPO_DIR} to ${DEPLOY_DIR}"

require_command rsync
require_command tar
require_command sudo
require_command systemctl
require_command curl

if [[ ! -d "${DEPLOY_DIR}" ]]; then
  echo "Deployment directory does not exist: ${DEPLOY_DIR}" >&2
  exit 1
fi

if [[ ! -d "${REPO_DIR}/backend" || ! -d "${REPO_DIR}/frontend" ]]; then
  echo "Run this script from the ItsMe repository checkout." >&2
  exit 1
fi

if [[ ! -x "${DEPLOY_DIR}/backend/.venv/bin/python" ]]; then
  echo "Missing production backend virtualenv: ${DEPLOY_DIR}/backend/.venv" >&2
  exit 1
fi

if [[ ! -d "${DEPLOY_DIR}/frontend/node_modules" ]]; then
  echo "Missing production frontend dependencies: ${DEPLOY_DIR}/frontend/node_modules" >&2
  exit 1
fi

load_env_file "${BACKEND_ENV_FILE}"

timestamp="$(date -u +%Y%m%d-%H%M%S)"
backup_file="${BACKUP_DIR}/pre-deploy-${timestamp}.tgz"

echo "Creating backup: ${backup_file}"
sudo mkdir -p "${BACKUP_DIR}"
sudo tar \
  --exclude='backend/.venv' \
  --exclude='backend/.tmp' \
  --exclude='backend/.pip-audit-cache' \
  --exclude='frontend/node_modules' \
  --exclude='frontend/.next' \
  --exclude='.pytest_cache' \
  --exclude='pytest-cache-files-*' \
  -czf "${backup_file}" \
  -C "$(dirname "${DEPLOY_DIR}")" \
  "$(basename "${DEPLOY_DIR}")"

echo "Syncing source files"
sudo rsync -a --delete \
  --exclude='backend/.venv' \
  --exclude='backend/.tmp' \
  --exclude='backend/.pip-audit-cache' \
  --exclude='frontend/node_modules' \
  --exclude='frontend/.next' \
  --exclude='.env' \
  --exclude='.env.*' \
  --exclude='.pytest_cache' \
  --exclude='pytest-cache-files-*' \
  --exclude='__pycache__' \
  --exclude='*.pyc' \
  --exclude='*.zip' \
  --exclude='*.tgz' \
  "${REPO_DIR}/" "${DEPLOY_DIR}/"

echo "Fixing ownership"
sudo chown -R "${APP_USER}:${APP_GROUP}" "${DEPLOY_DIR}"

echo "Updating backend dependencies"
run_as_app "${DEPLOY_DIR}/backend/.venv/bin/python" -m pip install -r "${DEPLOY_DIR}/backend/requirements.txt"

echo "Running database migrations"
(
  cd "${DEPLOY_DIR}/backend"
  run_as_app env \
    APP_ENV="${APP_ENV:-production}" \
    DATABASE_URL="${DATABASE_URL}" \
    ./.venv/bin/python \
    -m alembic \
    upgrade head
)

echo "Updating frontend dependencies"
(
  cd "${DEPLOY_DIR}/frontend"
  run_as_app npm install
)

echo "Building frontend"
(
  cd "${DEPLOY_DIR}/frontend"
  run_as_app npm run build
)

echo "Restarting services"
sudo systemctl restart ai-avatar-api
sudo systemctl restart ai-avatar-beat
sudo systemctl restart ai-avatar-frontend
sudo systemctl restart "${WORKER_SERVICES[@]}"

echo "Checking service status"
sudo systemctl --no-pager --plain --quiet is-active ai-avatar-api
sudo systemctl --no-pager --plain --quiet is-active ai-avatar-beat
sudo systemctl --no-pager --plain --quiet is-active ai-avatar-frontend
for service in "${WORKER_SERVICES[@]}"; do
  sudo systemctl --no-pager --plain --quiet is-active "${service}"
done

echo "Checking public endpoints"
curl -fsS --max-time 15 "${BACKEND_HEALTH_URL}" >/dev/null
curl -fsS --max-time 15 "${BACKEND_STARTUP_URL}" >/dev/null
curl -fsSI --max-time 15 "${FRONTEND_HEALTH_URL}" >/dev/null

echo "Deployment complete."
echo "Backup: ${backup_file}"
