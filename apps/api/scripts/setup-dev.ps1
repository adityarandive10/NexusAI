$ErrorActionPreference = "Stop"

$repoRoot = Resolve-Path (Join-Path $PSScriptRoot "..\..\..")
$apiDir = Join-Path $repoRoot "apps\api"

function Set-EnvValue {
    param([string]$Path, [string]$Key, [string]$Value)

    $lines = if (Test-Path $Path) { @(Get-Content $Path) } else { @() }

    $updated = $false
    $newLines = foreach ($line in $lines) {
        if ($line -match "^$([regex]::Escape($Key))=") {
            "${Key}=${Value}"
            $updated = $true
        } else {
            $line
        }
    }
    if (-not $updated) {
        $newLines += "${Key}=${Value}"
    }
    $encoding = New-Object -TypeName System.Text.UTF8Encoding -ArgumentList $false
    [System.IO.File]::WriteAllLines($Path, [string[]]$newLines, $encoding)
}

$apiEnv = Join-Path $apiDir ".env"
if (-not (Test-Path $apiEnv)) {
    Copy-Item (Join-Path $apiDir ".env.example") $apiEnv
}

Set-EnvValue $apiEnv "APP_ENV" "development"
Set-EnvValue $apiEnv "DEV_AUTH_ENABLED" "true"
if (-not (Select-String -Path $apiEnv -Pattern '^DEV_AUTH_SECRET=.{32,}$' -Quiet)) {
    $randomBytes = New-Object byte[] 48
    $randomGenerator = [Security.Cryptography.RandomNumberGenerator]::Create()
    try {
        $randomGenerator.GetBytes($randomBytes)
    } finally {
        $randomGenerator.Dispose()
    }
    $devSecret = [Convert]::ToBase64String($randomBytes).TrimEnd("=")
    Set-EnvValue $apiEnv "DEV_AUTH_SECRET" $devSecret
}

& (Join-Path $repoRoot "scripts\dev-start.ps1")

Set-Location $apiDir
uv sync --all-groups
if ($LASTEXITCODE -ne 0) {
    throw "Failed to synchronize API dependencies."
}
uv run python -m alembic upgrade heads
if ($LASTEXITCODE -ne 0) {
    throw "Failed to apply API database migrations."
}
uv run python -c "from app.bootstrap_dev import bootstrap_development; result=bootstrap_development(); print('Development workspace ready: ' + result['workspace_uuid'])"
if ($LASTEXITCODE -ne 0) {
    throw "Failed to create the development workspace."
}
