$ErrorActionPreference = "Stop"

python --version
node --version

python (Join-Path $PSScriptRoot "secret-scan.py")

Push-Location (Join-Path $PSScriptRoot "..\backend")
python -m pip_audit -r requirements.txt
python -m compileall app migrations tests
$previousDatabaseUrl = $env:DATABASE_URL
if (-not $env:RELEASE_CHECK_DATABASE_URL) {
    $env:DATABASE_URL = "sqlite:///:memory:"
} else {
    $env:DATABASE_URL = $env:RELEASE_CHECK_DATABASE_URL
}
python -m alembic upgrade head
if ($null -eq $previousDatabaseUrl) {
    Remove-Item Env:\DATABASE_URL -ErrorAction SilentlyContinue
} else {
    $env:DATABASE_URL = $previousDatabaseUrl
}
python -m pytest tests -p no:cacheprovider
python -m pytest tests/test_staging_smoke.py -p no:cacheprovider
Pop-Location

Push-Location (Join-Path $PSScriptRoot "..\frontend")
npm audit
npm run lint
npm run typecheck
npm run test
npm run build
Pop-Location
