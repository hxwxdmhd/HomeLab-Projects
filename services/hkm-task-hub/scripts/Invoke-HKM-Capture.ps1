<#
Idempotent source capture, not an executor. Original legacy status is never promoted
to the canonical Task Hub status. No network beyond local Docker Engine.
#>
[CmdletBinding()]
param()
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
Set-Location $root
$lock = $null
$owned = $false
$mutex = [System.Threading.Mutex]::new($false, 'Local\HKM_TASK_HUB_CAPTURE')
try {
    $owned = $mutex.WaitOne(1000)
    if (-not $owned) { throw 'HKM capture already running.' }
    $tempDir = Join-Path $root '.runtime'
    if (-not (Test-Path -LiteralPath $tempDir)) {
        New-Item -ItemType Directory -Path $tempDir -Force | Out-Null
    }
    $user = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name
    $acl = Get-Acl -LiteralPath $tempDir
    foreach ($ace in $acl.Access) {
        $who=[string]$ace.IdentityReference
        if ($ace.AccessControlType -ne 'Allow' -or ($who -ne $user -and $who -notmatch 'SYSTEM$')) {
            throw 'Staging directory is not private, capture stopped'
        }
    }
    $temp = Join-Path $tempDir 'hkm_capture.jsonl'
    try {
        & python (Join-Path $PSScriptRoot 'legacy_capture.py') --out $temp
        if ($LASTEXITCODE -ne 0) { throw 'Legacy export failed' }
        docker compose cp 'scripts/ingest_jsonl.py' 'mcp:/tmp/hkm_ingest_jsonl.py' | Out-Null
        if ($LASTEXITCODE -ne 0) { throw 'Importer copy failed' }
        docker compose cp $temp 'mcp:/tmp/hkm_capture.jsonl' | Out-Null
        if ($LASTEXITCODE -ne 0) { throw 'Docker copy failed' }
        docker compose exec -T mcp python /tmp/hkm_ingest_jsonl.py /tmp/hkm_capture.jsonl --apply
        if ($LASTEXITCODE -ne 0) { throw 'Task Hub import failed' }
        & .\.venv\Scripts\python.exe scripts\nextcloud_safe_mirror.py
        if ($LASTEXITCODE -ne 0) { throw 'Safe Nextcloud mirror failed' }
        & .\.venv\Scripts\python.exe scripts\hkm_verifier.py
        if ($LASTEXITCODE -ne 0) { throw 'Independent review scan failed' }
        Write-Output 'HKM_CAPTURE_SYNC=PASS'
    } finally {
        Remove-Item -LiteralPath $temp -Force -ErrorAction SilentlyContinue
        docker compose exec -T -u root mcp rm -f /tmp/hkm_capture.jsonl 2>$null | Out-Null
    }
} finally {
    if ($owned) { $mutex.ReleaseMutex() }
    $mutex.Dispose()
}
