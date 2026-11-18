<#
.SYNOPSIS
    Automated PostgreSQL Database Backup Script for Docker Compose Environments.

.DESCRIPTION
    Creates a timestamped, compressed custom-format (`-Fc`) PostgreSQL dump of the
    `ledgerforge` database running inside the `db` Docker Compose service container,
    copies the backup archive to the local project `backups/` directory, and cleans up
    temporary files inside the container.
#>

# Halt execution immediately if any PowerShell cmdlet encounters a terminating or non-terminating error
$ErrorActionPreference = "Stop"

# Resolve project root directory (one level above the scripts folder) and target backup directory
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$BackupDir = Join-Path $ProjectRoot "backups"

# Ensure the local backups directory exists without failing if it is already present
New-Item -ItemType Directory -Path $BackupDir -Force | Out-Null

# Generate a unique timestamped filename for both host and container dump artifacts
$Timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
$BackupFile = Join-Path $BackupDir "ledgerforge_$Timestamp.dump"
$ContainerBackup = "/tmp/ledgerforge_$Timestamp.dump"

Write-Host "Starting PostgreSQL backup..."

# Query Docker Compose for the container ID of the running 'db' service
$DbContainerId = docker compose ps -q db

# Abort if the database container is stopped or missing
if (-not $DbContainerId) {
    throw "Database container is not running."
}

# Execute pg_dump inside the container (-T disables pseudo-TTY allocation for non-interactive script safety)
# -Fc produces a compressed custom-format archive suitable for pg_restore
docker compose exec -T db pg_dump -U appuser -d ledgerforge -Fc -f $ContainerBackup

# Verify native command exit code since PowerShell's $ErrorActionPreference does not catch external CLI failures
if ($LASTEXITCODE -ne 0) {
    throw "Database backup failed."
}

# Transfer the generated dump archive from the container's /tmp directory to the host machine
docker cp "${DbContainerId}:$ContainerBackup" $BackupFile

if ($LASTEXITCODE -ne 0) {
    throw "Failed to copy backup to local machine."
}

# Clean up the temporary backup file inside the container to prevent ephemeral disk bloat
docker compose exec -T db rm -f $ContainerBackup

Write-Host "Backup completed successfully!"
Write-Host "Backup location: $BackupFile"

# Output summary metadata (filename, byte size, and modification timestamp) of the created backup file
Get-Item $BackupFile | Select-Object Name, Length, LastWriteTime