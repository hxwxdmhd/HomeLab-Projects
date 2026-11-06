<# HKM Task Hub bounded local agent job. No external publishing/payment/cloud calls. #>
[CmdletBinding()]
param([switch]$DryRun)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
$mutex = [System.Threading.Mutex]::new($false,'Local\HKM_TASK_HUB_DISPATCH')
$lockOwned = $false
try {
    $lockOwned = $mutex.WaitOne(500)
    if (-not $lockOwned) { Write-Output 'DISPATCH_SKIP_LOCKED'; exit 0 }
    Set-Location $root
    $free = (Get-PSDrive C).Free
    if ($free -lt 20GB) { throw 'C_GATE: below 20 GiB, local LLM dispatch blocked' }
    $python = Join-Path $root '.venv\Scripts\python.exe'
    if (-not (Test-Path $python)) { throw 'Private HKM Python venv is missing' }
    $required = @('hkm-task-hub-postgres-1','hkm-task-hub-mcp-1')
    foreach ($name in $required) {
        $running = docker inspect -f '{{.State.Running}}' $name 2>$null
        if ($LASTEXITCODE -ne 0 -or ($running.Trim() -ne 'true')) {
            throw ("Required isolated container not running: " + $name)
        }
    }
    if ($DryRun) {
        & $python scripts/hkm_dispatch.py
    } else {
        & $python scripts/hkm_dispatch.py --run --auto-assign --limit 1
    }
    if ($LASTEXITCODE -ne 0) { throw 'HKM local dispatcher failed; review task audit' }
    Write-Output ('DISPATCH_RUN=' + $(if ($DryRun) {'PLAN_PASS'} else {'PASS'}))
} finally {
    if ($lockOwned) { $mutex.ReleaseMutex() }
    $mutex.Dispose()
}
