param(
    [switch]$Watch,
    [int]$IntervalSeconds = 20,
    [switch]$NoRestart,
    [int]$FailureThreshold = 3
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

function Write-Status {
    param(
        [string]$Level,
        [string]$Message
    )
    $ts = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    Write-Host "[$ts][$Level] $Message"
}

function Test-Http {
    param(
        [Parameter(Mandatory = $true)][string]$Url,
        [int]$TimeoutSec = 5
    )

    try {
        $response = Invoke-WebRequest -UseBasicParsing -Uri $Url -TimeoutSec $TimeoutSec
        if ($response.StatusCode -ge 200 -and $response.StatusCode -lt 400) {
            return $true
        }
        return $false
    } catch {
        return $false
    }
}

function Get-RunningServices {
    try {
        $services = docker compose ps --services --filter status=running 2>$null
        if (-not $services) { return @() }
        return ($services -split "`r?`n" | Where-Object { $_ -and $_.Trim().Length -gt 0 })
    } catch {
        return @()
    }
}

function Restart-Services {
    param([string[]]$Services)

    if (-not $Services -or $Services.Count -eq 0) { return }
    if ($NoRestart) {
        Write-Status "WARN" "Detected issues in: $($Services -join ', ') (NoRestart enabled, skipping restart)"
        return
    }

    Write-Status "WARN" "Restarting services: $($Services -join ', ')"
    docker compose up -d --no-deps $Services | Out-Null
    Start-Sleep -Seconds 5
}

function Check-And-Heal {
    $criticalServices = @(
        "backend-api",
        "frontend-dashboard",
        "postgres",
        "kafka",
        "redis"
    )

    $running = Get-RunningServices
    $toRestart = New-Object System.Collections.Generic.List[string]

    foreach ($svc in $criticalServices) {
        if ($running -notcontains $svc) {
            Write-Status "ERROR" "Service not running: $svc"
            $toRestart.Add($svc)
        }
    }

    $frontendOk = Test-Http -Url "http://localhost:5173" -TimeoutSec 5
    if (-not $frontendOk) {
        $script:frontendFailCount++
        Write-Status "WARN" "Frontend check failed ($script:frontendFailCount/$FailureThreshold): http://localhost:5173"
        if ($script:frontendFailCount -ge $FailureThreshold -and -not $toRestart.Contains("frontend-dashboard")) {
            $toRestart.Add("frontend-dashboard")
        }
    } else {
        $script:frontendFailCount = 0
    }

    $backendHealthOk = Test-Http -Url "http://localhost:9000/health" -TimeoutSec 5
    if (-not $backendHealthOk) {
        $script:backendHealthFailCount++
        Write-Status "WARN" "Backend health failed ($script:backendHealthFailCount/$FailureThreshold): http://localhost:9000/health"
        if ($script:backendHealthFailCount -ge $FailureThreshold -and -not $toRestart.Contains("backend-api")) {
            $toRestart.Add("backend-api")
        }
    } else {
        $script:backendHealthFailCount = 0
    }

    $transactionsOk = Test-Http -Url "http://localhost:9000/api/v1/transactions?limit=1" -TimeoutSec 8
    $alertsOk = Test-Http -Url "http://localhost:9000/api/v1/alerts?limit=1" -TimeoutSec 8
    $summaryOk = Test-Http -Url "http://localhost:9000/api/v1/dashboard/summary" -TimeoutSec 8

    if (-not ($transactionsOk -and $alertsOk -and $summaryOk)) {
        $script:backendApiFailCount++
        Write-Status "WARN" "Backend API checks failed ($script:backendApiFailCount/$FailureThreshold): transactions/alerts/summary"
        if ($script:backendApiFailCount -ge $FailureThreshold -and -not $toRestart.Contains("backend-api")) {
            $toRestart.Add("backend-api")
        }
    } else {
        $script:backendApiFailCount = 0
    }

    if ($toRestart.Count -gt 0) {
        Restart-Services -Services $toRestart.ToArray()

        # Post-restart quick verify
        $postFrontend = Test-Http -Url "http://localhost:5173" -TimeoutSec 8
        $postBackend = Test-Http -Url "http://localhost:9000/health" -TimeoutSec 8
        if ($postFrontend -and $postBackend) {
            Write-Status "INFO" "Auto-heal completed. Frontend and backend are reachable."
        } else {
            Write-Status "ERROR" "Auto-heal attempted, but one or more endpoints are still failing."
            Write-Status "INFO" "Check logs with: docker compose logs --since=3m backend-api frontend-dashboard"
        }
        return
    }

    Write-Status "OK" "All critical services and API checks are healthy."
}

if ($Watch) {
    $script:frontendFailCount = 0
    $script:backendHealthFailCount = 0
    $script:backendApiFailCount = 0
    Write-Status "INFO" "Starting auto-heal watch loop (interval: $IntervalSeconds seconds)"
    while ($true) {
        Check-And-Heal
        Start-Sleep -Seconds $IntervalSeconds
    }
} else {
    $script:frontendFailCount = 0
    $script:backendHealthFailCount = 0
    $script:backendApiFailCount = 0
    Check-And-Heal
}
