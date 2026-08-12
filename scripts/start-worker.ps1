param(
  [ValidateSet("default", "avatar", "voice", "video", "billing", "maintenance", "webhooks")]
  [string]$Queue = "default",
  [string]$Pool = ""
)

$ErrorActionPreference = "Stop"
$concurrencyByQueue = @{
  default = $env:WORKER_DEFAULT_CONCURRENCY
  avatar = $env:WORKER_AVATAR_CONCURRENCY
  voice = $env:WORKER_VOICE_CONCURRENCY
  video = $env:WORKER_VIDEO_CONCURRENCY
  billing = $env:WORKER_BILLING_CONCURRENCY
  maintenance = $env:WORKER_MAINTENANCE_CONCURRENCY
  webhooks = $env:WORKER_WEBHOOK_CONCURRENCY
}
$concurrency = $concurrencyByQueue[$Queue]
if (-not $concurrency) {
  $concurrency = "1"
}

if (-not $Pool) {
  $Pool = if ($IsWindows -or $env:OS -eq "Windows_NT") { "solo" } else { "prefork" }
}

$nodeName = "worker-$Queue@$env:COMPUTERNAME"

Set-Location (Join-Path $PSScriptRoot "..\backend")
$pythonBin = if ($env:PYTHON_BIN) { $env:PYTHON_BIN } else { ".\.venv\Scripts\python.exe" }
if (-not (Test-Path $pythonBin)) {
  $pythonBin = "python"
}
& $pythonBin -m celery -A app.core.celery_app.celery_app worker --loglevel=INFO --queues=$Queue --concurrency=$concurrency --pool=$Pool --hostname=$nodeName
