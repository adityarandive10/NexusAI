$ErrorActionPreference = "Stop"

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$desktopRegistryPaths = @(
    "HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall\*",
    "HKLM:\Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\*",
    "HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\*"
)
$desktopApp = Get-ItemProperty -Path $desktopRegistryPaths -ErrorAction SilentlyContinue |
    Where-Object { $_.DisplayName -like "*Docker Desktop*" } |
    Select-Object -First 1

$desktopPaths = @()
if ($desktopApp -and $desktopApp.InstallLocation) {
    $desktopPaths += Join-Path $desktopApp.InstallLocation "Docker Desktop.exe"
}
$desktopPaths += @(
    (Join-Path $env:ProgramFiles "Docker\Docker\Docker Desktop.exe"),
    (Join-Path $env:LOCALAPPDATA "Programs\Docker\Docker\Docker Desktop.exe")
)
$desktopExecutable = $desktopPaths |
    Where-Object { Test-Path -LiteralPath $_ } |
    Select-Object -First 1
if (-not $desktopExecutable) {
    throw "Docker Desktop is not installed. Install Docker Desktop for Windows, then rerun this script."
}

if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    throw "The Docker CLI is not available in PATH. Repair or reinstall Docker Desktop, then rerun this script."
}

docker info --format '{{.ServerVersion}}' 2>$null | Out-Null
if ($LASTEXITCODE -ne 0) {
    $dockerContext = & docker context show 2>$null
    if ($LASTEXITCODE -ne 0) {
        $dockerContext = "unknown"
    }
    throw "Docker Desktop is installed, but its Engine is unavailable (context: $dockerContext). Start Docker Desktop, wait until the Engine is running, and rerun this script. If it remains unavailable, check Docker Desktop's WSL 2/Linux engine settings."
}

$uvCommand = Get-Command uv -ErrorAction SilentlyContinue
if (-not $uvCommand) {
    throw "uv is required to verify the API database connection. Install uv, then rerun this script."
}

Set-Location $repoRoot
$composeOutput = docker compose config --format json
if ($LASTEXITCODE -ne 0) {
    throw "Docker Compose could not resolve docker-compose.yml and the root .env file."
}
$composeConfig = ($composeOutput -join [Environment]::NewLine) | ConvertFrom-Json
$postgres = $composeConfig.services.postgres
if (-not $postgres) {
    throw "The Compose configuration does not define the postgres service."
}
$portMapping = @($postgres.ports | Where-Object {
    [string]$_.target -eq "5432" -and
    [string]$_.published -eq "5433" -and
    $_.host_ip -eq "127.0.0.1"
})
if ($portMapping.Count -eq 0) {
    throw "PostgreSQL must publish container port 5432 on 127.0.0.1:5433. Set POSTGRES_PORT=5433 in the root .env file."
}

docker compose up -d postgres
if ($LASTEXITCODE -ne 0) {
    throw "Docker Compose failed to start PostgreSQL. Existing volumes were left untouched."
}

$containerId = $null
$healthy = $false
$deadline = (Get-Date).AddSeconds(120)
do {
    $containerId = & docker compose ps -q postgres
    if ($LASTEXITCODE -ne 0) {
        throw "Could not inspect the PostgreSQL Compose service."
    }
    if ($containerId) {
        $healthStatus = & docker inspect --format '{{if .State.Health}}{{.State.Health.Status}}{{else}}missing{{end}}' $containerId
        if ($LASTEXITCODE -eq 0 -and $healthStatus.Trim() -eq "healthy") {
            $healthy = $true
            break
        }
        if ($LASTEXITCODE -eq 0 -and $healthStatus.Trim() -eq "unhealthy") {
            throw "PostgreSQL is unhealthy. Inspect its logs with 'docker compose logs postgres'."
        }
    }
    Start-Sleep -Seconds 2
} while ((Get-Date) -lt $deadline)

if (-not $healthy) {
    throw "PostgreSQL did not become healthy within 120 seconds. Inspect its status with 'docker compose ps postgres'."
}

docker compose exec -T postgres sh -c 'pg_isready -U "$POSTGRES_USER" -d "$POSTGRES_DB"'
if ($LASTEXITCODE -ne 0) {
    throw "The PostgreSQL container is healthy, but pg_isready could not verify database readiness."
}

$apiDir = Join-Path $repoRoot "apps\api"
Set-Location $apiDir
uv run python -c "from sqlalchemy import create_engine, text; from sqlalchemy.engine import make_url; from app.core.config import get_settings; u=make_url(get_settings().database_url); e=create_engine(u, connect_args={'connect_timeout':5}); c=e.connect(); r=c.execute(text('select current_database(), current_user')).one(); print(f'Backend database connection OK: database={r[0]}, user={r[1]}, host={u.host}, port={u.port}'); c.close(); e.dispose()"
if ($LASTEXITCODE -ne 0) {
    throw "The API could not connect using its configured DATABASE_URL. Check apps/api/.env against the Compose PostgreSQL credentials and port."
}

Write-Host "NexusAI development database is ready on 127.0.0.1:5433."
