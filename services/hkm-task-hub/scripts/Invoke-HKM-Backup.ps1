<# PostgreSQL AES-256-GCM backup and actual restore probe.
Separate HKM project; does not touch the unrelated HLS PostgreSQL.
No external uploads, no deletion of previous encrypted snapshots.
#>
[CmdletBinding()]
param()
$ErrorActionPreference='Stop'
$base=Split-Path $PSScriptRoot -Parent
Set-Location $base
$runtime=Join-Path $base '.runtime'
$projects=Split-Path (Split-Path (Split-Path $base -Parent) -Parent) -Parent
$backup=Join-Path $projects 'HKM-Task-Hub-Backups'
New-Item -ItemType Directory -Force $runtime | Out-Null
New-Item -ItemType Directory -Force $backup | Out-Null
$user=[System.Security.Principal.WindowsIdentity]::GetCurrent().Name
foreach ($folder in @($runtime,$backup)) {
    $acl=Get-Acl -LiteralPath $folder
    foreach($ace in $acl.Access) {
        $who=[string]$ace.IdentityReference
        if($ace.AccessControlType -ne 'Allow' -or ($who -ne $user -and $who -notmatch 'SYSTEM$')) {
            throw "Backup directory permissions are not private: $folder"
        }
    }
}
$stamp=(Get-Date).ToUniversalTime().ToString('yyyyMMddTHHmmssZ')
$nonce=[guid]::NewGuid().ToString('N').Substring(0,8)
$containerDump='/tmp/hkm_'+$stamp+'_'+$nonce+'.dump'
$clear=Join-Path $runtime ('hkm_'+$stamp+'_'+$nonce+'.dump')
$check=Join-Path $runtime ('hkm_'+$stamp+'_'+$nonce+'.restore.dump')
$encrypted=Join-Path $backup ('hkm_'+$stamp+'_'+$nonce+'.dump.aes')
$probe='hkm_restore_'+$nonce
$probeCreated=$false
try {
    docker compose exec -T postgres pg_dump -U hkm -d hkm_tasks -Fc -f $containerDump
    if($LASTEXITCODE -ne 0){throw 'pg_dump failed'}
    docker compose cp ('postgres:'+$containerDump) $clear | Out-Null
    if($LASTEXITCODE -ne 0){throw 'snapshot copy failed'}
    & .\.venv\Scripts\python.exe scripts\secure_backup.py encrypt --input $clear --output $encrypted
    if($LASTEXITCODE -ne 0){throw 'AES encryption failed'}
    & .\.venv\Scripts\python.exe scripts\secure_backup.py decrypt --input $encrypted --output $check
    if($LASTEXITCODE -ne 0){throw 'AES integrity validation failed'}
    docker compose cp $check ('postgres:/tmp/'+$probe+'.dump') | Out-Null
    if($LASTEXITCODE -ne 0){throw 'restore file copy failed'}
    docker compose exec -T postgres createdb -U hkm -O hkm $probe
    if($LASTEXITCODE -ne 0){throw 'restore probe database creation failed'}
    $probeCreated=$true
    docker compose exec -T postgres pg_restore --exit-on-error -U hkm -d $probe ('/tmp/'+$probe+'.dump')
    if($LASTEXITCODE -ne 0){throw 'pg_restore failed'}
    $count=docker compose exec -T postgres psql -U hkm -d $probe -tAc 'SELECT count(*) FROM hkm_tasks;'
    if($LASTEXITCODE -ne 0 -or -not ($count -match '^\s*\d+\s*$')){throw 'restored tables failed validation'}
    if([int]$count -lt 10){throw 'restored row count unexpectedly small'}
    Write-Output ('SECURE_BACKUP_RESTORE=PASS rows='+$count.Trim()+' file='+[System.IO.Path]::GetFileName($encrypted))
} finally {
    if($probeCreated){docker compose exec -T postgres dropdb -U hkm --if-exists $probe | Out-Null}
    docker compose exec -T postgres rm -f $containerDump ('/tmp/'+$probe+'.dump') 2>$null | Out-Null
    Remove-Item -LiteralPath $clear,$check -Force -ErrorAction SilentlyContinue
}
