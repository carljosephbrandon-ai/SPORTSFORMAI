$ErrorActionPreference = "Stop"

$rootDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$pidFile = Join-Path $rootDir ".dev-pids.json"

function Stop-ProcessTree {
    param(
        [int]$TargetPid
    )

    $taskKillOutput = cmd /c "taskkill /PID $TargetPid /T /F" 2>$null
    $exitCode = $LASTEXITCODE

    if ($exitCode -eq 0) {
        Write-Host "Stopped process tree rooted at PID $TargetPid."
    } else {
        Write-Host "PID $TargetPid was not running or could not be terminated."
        if ($taskKillOutput) {
            Write-Host $taskKillOutput
        }
    }
}

if (-not (Test-Path $pidFile)) {
    Write-Host "No PID file found at '$pidFile'. Nothing to stop."
    exit 0
}

$pidData = Get-Content $pidFile -Raw | ConvertFrom-Json
$pids = @($pidData.backend_pid, $pidData.frontend_pid) | Where-Object { $_ -and $_ -gt 0 }

foreach ($targetPid in $pids) {
    Stop-ProcessTree -TargetPid $targetPid
}

Remove-Item $pidFile -Force -ErrorAction SilentlyContinue
Write-Host "Done."
