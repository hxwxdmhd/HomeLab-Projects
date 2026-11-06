# Launches Codex with a Cloud-Safe HKM Task Hub credential for this process only.
# Does not persist the bearer token in Codex config, registry, logs or a shell profile.
[CmdletBinding()]
param(
    [switch]$CheckOnly,
    [Parameter(ValueFromRemainingArguments=$true)]
    [string[]]$CodexArgs
)
$ErrorActionPreference = 'Stop'
$envFile = Join-Path (Split-Path -Parent $PSScriptRoot) '.env'
if (-not (Test-Path -LiteralPath $envFile)) {
    throw 'HKM Task Hub .env missing. Run scripts/bootstrap_env.py first.'
}
$prefix = 'HKM_CLOUD_WORKER_TOKEN='
$line = Get-Content -LiteralPath $envFile -Encoding UTF8 | Where-Object { $_.StartsWith($prefix) } | Select-Object -First 1
if (-not $line -or $line.Length -le $prefix.Length + 31) {
    throw 'HKM_CLOUD_WORKER_TOKEN missing or invalid.'
}
$env:HKM_CLOUD_WORKER_TOKEN = $line.Substring($prefix.Length)
try {
    if ($CheckOnly) {
        Write-Output 'CODEX_CLOUD_SAFE_CREDENTIAL_READY'
        return
    }
    & codex @CodexArgs
    $code = $LASTEXITCODE
    if ($code -ne 0) { throw "Codex exited with status $code" }
} finally {
    Remove-Item Env:HKM_CLOUD_WORKER_TOKEN -ErrorAction SilentlyContinue
}
