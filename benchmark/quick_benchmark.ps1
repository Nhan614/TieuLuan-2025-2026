# ============================================================
# quick_benchmark.ps1 - Chay benchmark don gian nhat
# Tu dong seed data -> chay k6 -> in bang so lieu
#
# Cach chay:
#   .\benchmark\quick_benchmark.ps1
# ============================================================

$env:PYTHONIOENCODING = "utf-8"

$ResultsDir = "benchmark\results"
New-Item -ItemType Directory -Force -Path $ResultsDir | Out-Null
$Timestamp = (Get-Date -Format "yyyyMMdd_HHmmss")
$Global:Summary = @()

function Reset-Orders() {
    Write-Host "  >> Reset orders ve PENDING..." -ForegroundColor Yellow
    docker exec lastmile-postgres psql -U postgres -d lastmile -c "UPDATE orders SET status = 'PENDING';" 2>&1 | Out-Null
    Start-Sleep -Seconds 2
}

function Run-K6($target, $scenario) {
    Write-Host ""
    Write-Host "============================================" -ForegroundColor Cyan
    Write-Host "  $($target.ToUpper()) | $($scenario.ToUpper())" -ForegroundColor Cyan
    Write-Host "============================================" -ForegroundColor Cyan

    $outFile = "$ResultsDir\${target}_${scenario}_${Timestamp}.json"
    $output = k6 run --env TARGET=$target --env SCENARIO=$scenario --out "json=$outFile" benchmark/k6_routing.js 2>&1
    $output | ForEach-Object { Write-Host $_ }

    $avg = "N/A"; $p95 = "N/A"; $solver = "N/A"
    $httpLine   = $output | Where-Object { $_ -match "http_req_duration" } | Select-Object -First 1
    $solverLine = $output | Where-Object { $_ -match "solver_time_ms" }   | Select-Object -First 1
    if ($httpLine   -match "avg=([^\s,]+)") { $avg    = $Matches[1] }
    if ($httpLine   -match "p\(95\)=([^\s,]+)") { $p95 = $Matches[1] }
    if ($solverLine -match "avg=([^\s,]+)") { $solver = $Matches[1] }

    $Global:Summary += [PSCustomObject]@{
        Backend  = $target.ToUpper()
        Scenario = $scenario.ToUpper()
        Avg      = $avg
        P95      = $p95
        Solver   = $solver
    }
}

Write-Host ""
Write-Host "============================================" -ForegroundColor Green
Write-Host "  LAST MILE DELIVERY - AUTO BENCHMARK" -ForegroundColor Green
Write-Host "  Mo Grafana: http://localhost:3000" -ForegroundColor Yellow
Write-Host "============================================" -ForegroundColor Green

foreach ($scenario in @("small", "medium", "large")) {
    Write-Host ""
    Write-Host ">>> SEED DATA: $($scenario.ToUpper())" -ForegroundColor Magenta
    python benchmark/seed_benchmark_data.py --scenario $scenario --no-prompt
    Start-Sleep -Seconds 3

    Run-K6 "quarkus" $scenario
    Reset-Orders
    Run-K6 "fastapi" $scenario
    Reset-Orders
}

Write-Host ""
Write-Host "============================================" -ForegroundColor Green
Write-Host "  BANG KET QUA - DAN THANG VAO CHUONG 5" -ForegroundColor Green
Write-Host "============================================" -ForegroundColor Green
Write-Host ("{0,-10} {1,-10} {2,-18} {3,-18} {4}" -f "Backend","Scenario","Avg HTTP (ms)","p95 HTTP (ms)","Solver (ms)")
Write-Host ("-" * 75)
$Global:Summary | ForEach-Object {
    Write-Host ("{0,-10} {1,-10} {2,-18} {3,-18} {4}" -f $_.Backend, $_.Scenario, $_.Avg, $_.P95, $_.Solver)
}
Write-Host ""
Write-Host "Files luu tai: $ResultsDir\" -ForegroundColor Gray
