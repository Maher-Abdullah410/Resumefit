# Daily PostgreSQL backup script with 7-day retention (Windows PowerShell).
param(
    [string]$BackupDir = ".\backups",
    [int]$RetentionDays = 7,
    [string]$DatabaseUrl = $env:DATABASE_URL
)

if (-not $DatabaseUrl) {
    Write-Error "Set DATABASE_URL environment variable or pass -DatabaseUrl."
    exit 1
}

New-Item -ItemType Directory -Path $BackupDir -Force | Out-Null
$stamp = (Get-Date).ToUniversalTime().ToString("yyyyMMdd_HHmmss")
$outFile = Join-Path $BackupDir "resumefit_$stamp.sql"
$pgUri = $DatabaseUrl -replace '^postgresql\+psycopg://', 'postgresql://'

pg_dump $pgUri -f $outFile
if ($LASTEXITCODE -ne 0) {
    Write-Error "pg_dump failed with exit code $LASTEXITCODE"
    exit $LASTEXITCODE
}

$cutoff = (Get-Date).AddDays(-$RetentionDays)
Get-ChildItem -Path $BackupDir -Filter "resumefit_*.sql" | Where-Object { $_.LastWriteTime -lt $cutoff } | Remove-Item -Force
Write-Output "Backup written to $outFile (retaining $RetentionDays days)."
