$ErrorActionPreference = "Stop"

# ============================================================
# Container Time-to-Ready Benchmark
#
# Đo thời gian từ khi docker restart hoàn tất
# đến khi endpoint health của backend phản hồi thành công.
#
# Chạy:
#   powershell -ExecutionPolicy Bypass -File benchmark/measure_startup.ps1
# ============================================================

$MEASUREMENTS = 5
$TIMEOUT_SECONDS = 60
$POLL_INTERVAL_MS = 50

function Measure-StartupTime {
    param(
        [string]$Target,
        [int]$Port
    )

    $containerName = "lastmile-$Target"
    $url = "http://localhost:$Port/api/v1/map/health"

    $results = @()

    Write-Host ""
    Write-Host "=============================================" -ForegroundColor Cyan
    Write-Host " Measuring $Target" -ForegroundColor Yellow
    Write-Host " Container : $containerName" -ForegroundColor Gray
    Write-Host " Health    : $url" -ForegroundColor Gray
    Write-Host "=============================================" -ForegroundColor Cyan

    for ($i = 1; $i -le $MEASUREMENTS; $i++) {

        Write-Host ""
        Write-Host "  [$i/$MEASUREMENTS] Restarting container..." -ForegroundColor Gray

        # Đảm bảo container đang chạy trước khi restart
        docker restart $containerName | Out-Null

        # Bắt đầu đo ngay sau khi docker restart hoàn tất
        $stopwatch = [System.Diagnostics.Stopwatch]::StartNew()

        $ready = $false

        while ($stopwatch.Elapsed.TotalSeconds -lt $TIMEOUT_SECONDS) {

            try {
                $response = Invoke-RestMethod `
                    -Uri $url `
                    -Method Get `
                    -TimeoutSec 1 `
                    -ErrorAction Stop

                $ready = $true
                break
            }
            catch {
                Start-Sleep -Milliseconds $POLL_INTERVAL_MS
            }
        }

        $stopwatch.Stop()

        if ($ready) {

            $ms = [math]::Round(
                $stopwatch.Elapsed.TotalMilliseconds
            )

            $results += $ms

            Write-Host `
                "  [OK] Ready after $ms ms" `
                -ForegroundColor Green
        }
        else {

            Write-Host `
                "  [FAIL] Backend did not become ready within $TIMEOUT_SECONDS seconds" `
                -ForegroundColor Red
        }

        # Nghỉ giữa các lần đo
        if ($i -lt $MEASUREMENTS) {
            Start-Sleep -Seconds 2
        }
    }

    return $results
}


function Get-Median {
    param(
        [array]$Values
    )

    $sorted = $Values | Sort-Object
    $count = $sorted.Count

    if ($count -eq 0) {
        return -1
    }

    if ($count % 2 -eq 1) {
        return $sorted[
            [math]::Floor($count / 2)
        ]
    }

    $middle1 = $sorted[($count / 2) - 1]
    $middle2 = $sorted[$count / 2]

    return [math]::Round(
        ($middle1 + $middle2) / 2
    )
}


function Show-Statistics {
    param(
        [string]$Target,
        [array]$Values
    )

    if ($Values.Count -eq 0) {
        return $null
    }

    $min = ($Values | Measure-Object -Minimum).Minimum
    $max = ($Values | Measure-Object -Maximum).Maximum
    $avg = ($Values | Measure-Object -Average).Average
    $median = Get-Median $Values

    $avg = [math]::Round($avg)

    Write-Host ""
    Write-Host "  $Target results:" -ForegroundColor Yellow
    Write-Host "    Measurements : $($Values -join ', ') ms"
    Write-Host "    Min          : $min ms"
    Write-Host "    Median       : $median ms"
    Write-Host "    Average      : $avg ms"
    Write-Host "    Max          : $max ms"

    return @{
        Target = $Target
        Min = $min
        Median = $median
        Average = $avg
        Max = $max
    }
}


# ============================================================
# MAIN
# ============================================================

Write-Host ""
Write-Host "====================================================" -ForegroundColor Cyan
Write-Host "     CONTAINER TIME-TO-READY BENCHMARK" -ForegroundColor Cyan
Write-Host "====================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Measurements per backend : $MEASUREMENTS"
Write-Host "Polling interval         : $POLL_INTERVAL_MS ms"
Write-Host "Maximum startup timeout  : $TIMEOUT_SECONDS s"
Write-Host ""
Write-Host "Definition:"
Write-Host "Time from docker restart completion until"
Write-Host "the backend health endpoint responds successfully."
Write-Host ""


# ============================================================
# FASTAPI
# ============================================================

Write-Host "Step 1: FastAPI" -ForegroundColor Yellow

$fastapiValues = Measure-StartupTime `
    -Target "fastapi" `
    -Port 8000

$fastapiStats = Show-Statistics `
    -Target "FastAPI" `
    -Values $fastapiValues


# ============================================================
# QUARKUS
# ============================================================

Write-Host ""
Write-Host "Step 2: Quarkus" -ForegroundColor Yellow

$quarkusValues = Measure-StartupTime `
    -Target "quarkus" `
    -Port 8080

$quarkusStats = Show-Statistics `
    -Target "Quarkus" `
    -Values $quarkusValues


# ============================================================
# COMPARISON
# ============================================================

Write-Host ""
Write-Host "====================================================" -ForegroundColor Cyan
Write-Host "                    COMPARISON" -ForegroundColor Cyan
Write-Host "====================================================" -ForegroundColor Cyan

if ($null -ne $fastapiStats -and $null -ne $quarkusStats) {

    Write-Host ""
    Write-Host "Backend       Min       Median       Average       Max"
    Write-Host "--------------------------------------------------------"

    Write-Host (
        "FastAPI       {0} ms    {1} ms       {2} ms        {3} ms" -f `
        $fastapiStats.Min,
        $fastapiStats.Median,
        $fastapiStats.Average,
        $fastapiStats.Max
    )

    Write-Host (
        "Quarkus       {0} ms    {1} ms       {2} ms        {3} ms" -f `
        $quarkusStats.Min,
        $quarkusStats.Median,
        $quarkusStats.Average,
        $quarkusStats.Max
    )

    Write-Host ""

    $medianDiff = [math]::Round(
        $quarkusStats.Median - $fastapiStats.Median
    )

    if ($medianDiff -gt 0) {

        Write-Host (
            ">> FastAPI has lower median Time-to-Ready by $medianDiff ms."
        ) -ForegroundColor Green

    }
    elseif ($medianDiff -lt 0) {

        Write-Host (
            ">> Quarkus has lower median Time-to-Ready by $([math]::Abs($medianDiff)) ms."
        ) -ForegroundColor Green

    }
    else {

        Write-Host (
            ">> Both backends have the same median Time-to-Ready."
        ) -ForegroundColor Green
    }
}

Write-Host ""
Write-Host "====================================================" -ForegroundColor Cyan
Write-Host "NOTE" -ForegroundColor Yellow
Write-Host "===================================================="
Write-Host ""
Write-Host "This benchmark measures Container Time-to-Ready."
Write-Host "It includes the time required for the container and"
Write-Host "application to become ready to serve requests."
Write-Host ""
Write-Host "It should not be interpreted as pure framework startup"
Write-Host "time because Docker/container startup overhead is included."
Write-Host ""