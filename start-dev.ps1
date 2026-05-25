param(
    [string]$BackendHost = "127.0.0.1",
    [int]$BackendPort = 8000,
    [string]$FrontendHost = "127.0.0.1",
    [int]$FrontendPort = 5173
)

$ErrorActionPreference = "Stop"

$rootDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$backendDir = Join-Path $rootDir "backend"
$frontendDir = Join-Path $rootDir "frontend"
$pidFile = Join-Path $rootDir ".dev-pids.json"

function Test-PortInUse {
    param(
        [int]$Port
    )

    try {
        $listener = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction Stop |
            Select-Object -First 1
        return $null -ne $listener
    } catch {
        return $false
    }
}

$backendPythonCandidates = @(
    Join-Path $backendDir ".venv312\Scripts\python.exe"
    Join-Path $backendDir ".venv\Scripts\python.exe"
)
$backendPython = $backendPythonCandidates | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $backendPython) {
    $expected = ($backendPythonCandidates -join "', '")
    throw "Backend virtual environment not found. Expected one of '$expected'. Run backend setup first."
}

if (Test-PortInUse -Port $BackendPort) {
    throw "Backend port $BackendPort is already in use. Stop the existing service or run .\start-dev.ps1 -BackendPort <new_port>."
}

if (Test-PortInUse -Port $FrontendPort) {
    throw "Frontend port $FrontendPort is already in use. Stop the existing service or run .\start-dev.ps1 -FrontendPort <new_port>."
}

$npmCommand = (Get-Command npm -ErrorAction SilentlyContinue).Source
if (-not $npmCommand) {
    $fallbackNpm = "C:\Program Files\nodejs\npm.cmd"
    if (Test-Path $fallbackNpm) {
        $npmCommand = $fallbackNpm
    } else {
        throw "npm not found. Install Node.js LTS and reopen your shell."
    }
}

$nodeDir = Split-Path -Parent $npmCommand

$backendCommand = @"
Set-Location '$backendDir'
& '$backendPython' -m uvicorn app.main:app --host $BackendHost --port $BackendPort
"@

$frontendCommand = @"
`$env:Path = '$nodeDir;' + `$env:Path
`$env:VITE_API_URL = 'http://$BackendHost`:$BackendPort'
Set-Location '$frontendDir'
& '$npmCommand' run dev -- --host $FrontendHost --port $FrontendPort
"@

$backendProcess = Start-Process -FilePath "powershell.exe" -ArgumentList @(
    "-NoExit",
    "-ExecutionPolicy",
    "Bypass",
    "-Command",
    $backendCommand
) -PassThru

$frontendProcess = Start-Process -FilePath "powershell.exe" -ArgumentList @(
    "-NoExit",
    "-ExecutionPolicy",
    "Bypass",
    "-Command",
    $frontendCommand
) -PassThru

[pscustomobject]@{
    backend_pid = $backendProcess.Id
    frontend_pid = $frontendProcess.Id
    started_at_utc = [DateTime]::UtcNow.ToString("o")
} | ConvertTo-Json | Set-Content -Path $pidFile -Encoding UTF8

Write-Host "Started backend (PID: $($backendProcess.Id)) on http://$BackendHost`:$BackendPort"
Write-Host "Started frontend (PID: $($frontendProcess.Id)) on http://$FrontendHost`:$FrontendPort"
Write-Host "PID file: $pidFile"
Write-Host "Use .\stop-dev.ps1 to stop both processes."
