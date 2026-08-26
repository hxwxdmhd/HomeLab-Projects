param(
  [string]$Python = "python",
  [string]$Repo = "G:\Homelab",
  [string]$ControlPlaneBaseUrl = "http://127.0.0.1:8090",
  [string]$Out = ".\HLS_PR83_LIVE_GATE_EVIDENCE.json",
  [string[]]$AgentRunsFilter = @()
)

$ErrorActionPreference = "Stop"

$Collector = Join-Path $PSScriptRoot "hls_pr83_live_gate_collector.py"
$Args = @(
  $Collector,
  "--repo", $Repo,
  "--control-plane-base-url", $ControlPlaneBaseUrl,
  "--candidate-branch", "hermes/unblock-cp83-20260825-1040",
  "--candidate-commit", "d90a99e752ffa68d7d8a5798939fd57b68fc41c0",
  "--approval-id", "APR-PROMOTE-CP83",
  "--out", $Out
)

foreach ($Filter in $AgentRunsFilter) {
  $Args += @("--agent-runs-filter", $Filter)
}

& $Python @Args
exit $LASTEXITCODE
