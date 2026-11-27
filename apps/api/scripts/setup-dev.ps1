$ErrorActionPreference = "Stop"

$repoRoot = Resolve-Path (Join-Path $PSScriptRoot "..\..\..")
$apiDir = Join-Path $repoRoot "apps\api"
$webDir = Join-Path $repoRoot "apps\web"

function Set-EnvValue {
    param([string]$Path, [string]$Key, [string]$Value)

    $lines = @()
    if (Test-Path $Path) {
        $lines = Get-Content $Path
    }

    $updated = $false
    $newLines = foreach ($line in $lines) {
        if ($line -match "^${Key}=") {
            "${Key}=${Value}"
            $updated = $true
        } else {
            $line
        }
    }
    if (-not $updated) {
        $newLines += "${Key}=${Value}"
    }
    Set-Content -Path $Path -Value $newLines -Encoding UTF8
}

$occupied5432 = Get-NetTCPConnection -State Listen -LocalPort 5432 -ErrorAction SilentlyContinue
$postgresPort = if ($occupied5432) { 5433 } else { 5432 }

Set-EnvValue (Join-Path $repoRoot ".env") "POSTGRES_PORT" "$postgresPort"
Set-EnvValue (Join-Path $repoRoot ".env") "POSTGRES_USER" "nexusai"
Set-EnvValue (Join-Path $repoRoot ".env") "POSTGRES_PASSWORD" "nexusai_dev"
Set-EnvValue (Join-Path $repoRoot ".env") "POSTGRES_DB" "nexusai"

$dockerDesktop = "C:\Program Files\Docker\Docker\Docker Desktop.exe"
docker info *> $null
if ($LASTEXITCODE -ne 0) {
    $dockerDesktopStarted = $false
    if (Test-Path $dockerDesktop) {
        Start-Process $dockerDesktop | Out-Null
        $dockerDesktopStarted = $true
    } else {
        docker desktop start *> $null
        if ($LASTEXITCODE -eq 0) {
            $dockerDesktopStarted = $true
        }
    }
    if ($dockerDesktopStarted) {
        $deadline = (Get-Date).AddSeconds(90)
        do {
            Start-Sleep -Seconds 2
            docker info *> $null
        } while ($LASTEXITCODE -ne 0 -and (Get-Date) -lt $deadline)
    }
}
if ($LASTEXITCODE -ne 0) {
    throw "Docker Desktop/daemon is unavailable. Start Docker Desktop and rerun this script."
}

Set-Location $repoRoot
docker compose up -d postgres
if ($LASTEXITCODE -ne 0) {
    throw "PostgreSQL container failed to start."
}

$deadline = (Get-Date).AddSeconds(90)
do {
    Start-Sleep -Seconds 2
    $tcp = Test-NetConnection -ComputerName 127.0.0.1 -Port $postgresPort -InformationLevel Quiet
} while (-not $tcp -and (Get-Date) -lt $deadline)
if (-not $tcp) {
    throw "PostgreSQL container did not become healthy."
}

$apiEnv = Join-Path $apiDir ".env"
if (-not (Test-Path $apiEnv)) {
    Copy-Item (Join-Path $apiDir ".env.example") $apiEnv
}

$devSecret = [Convert]::ToBase64String([Security.Cryptography.RandomNumberGenerator]::GetBytes(48)).TrimEnd("=")
Set-EnvValue $apiEnv "APP_ENV" "development"
Set-EnvValue $apiEnv "DATABASE_URL" "postgresql+psycopg://nexusai:nexusai_dev@127.0.0.1:${postgresPort}/nexusai"
Set-EnvValue $apiEnv "DEV_AUTH_ENABLED" "true"
Set-EnvValue $apiEnv "DEV_AUTH_SECRET" "$devSecret"

Set-Location $apiDir
uv sync --all-groups
uv run alembic upgrade heads
uv run python -m app.bootstrap_dev
