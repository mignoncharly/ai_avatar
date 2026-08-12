#!/usr/bin/env bash
set -euo pipefail

python --version
node --version

python scripts/secret-scan.py

pushd backend >/dev/null
python -m pip_audit -r requirements.txt
python -m compileall app migrations tests
DATABASE_URL="${RELEASE_CHECK_DATABASE_URL:-sqlite:///:memory:}" python -m alembic upgrade head
python -m pytest tests -p no:cacheprovider
python -m pytest tests/test_staging_smoke.py -p no:cacheprovider
popd >/dev/null

pushd frontend >/dev/null
npm audit
npm run lint
npm run typecheck
npm run test
npm run build
popd >/dev/null
