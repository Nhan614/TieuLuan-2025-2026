# ============================================================
# run_benchmark.ps1 – Windows PowerShell Benchmark Runner
#
# Chạy toàn bộ benchmark tự động: seed data -> k6 -> lưu kết quả
# Yêu cầu:
#   - k6 đã được cài đặt: winget install k6 (hoặc choco install k6)
#   - Docker containers đang chạy: docker-compose -f docker-compose.full.yml up -d
#   - Python + psycopg2-binary: pip install psycopg2-binary
#
# Cách chạy (từ thư mục gốc dự án):
#   .\benchmark\run_benchmark.ps1
#
# Tùy chọn:
#   .\benchmark\run_benchmark.ps1 -SkipHealth      # Bỏ qua health check
#   .\benchmark\run_benchmark.ps1 -Scenario medium  # Chỉ chạy 1 kịch bản
#   .\benchmark\run_benchmark.ps1 -Target fastapi   # Chỉ test 1 backend
# ============================================================

param(
    [string]$Scenario = "all",         # all | small | medium | large
    [string]$Target   = "both",        # both | fastapi | quarkus
    [switch]$SkipHealth = $false,      # Bỏ qua health check pre-flight
    [switch]$SkipSeed   = $false       # Bỏ qua seed (dùng data hiện có)
)

$ErrorActionPreference = "Stop"

# ── Màu sắc terminal ────────────────────────────────────────
function Write-Header($msg) { Write-Host "`n$('='*60)" -ForegroundColor Cyan; Write-Host "  $msg" -ForegroundColor Cyan; Write-Host $('='*60) -ForegroundColor Cyan }
function Write-Step($msg)   { Write-Host "`n>>> $msg" -ForegroundColor Yellow }
function Write-OK($msg)     { Write-Host "  ✅ $msg" -ForegroundColor Green }
function Write-Fail($msg)   { Write-Host "  ❌ $msg" -ForegroundColor Red }
function Write-Info($msg)   { Write-Host "  ℹ  $msg" -ForegroundColor Gray }

# ── Cấu hình ─────────────────────────────────────────────────
$ResultsDir = "benchmark\results"
$Timestamp  = (Get-Date -Format "yyyyMMdd_HHmmss")

$Scenarios = if ($Scenario -eq "all") { @("small", "medium", "large") } else { @($Scenario) }
$Targets   = if ($Target -eq "both")  { @("fastapi", "quarkus") }        else { @($Target) }

$PortMap = @{ fastapi = 8000; quarkus = 8080 }

# ── Tạo thư mục kết quả ─────────────────────────────────────
New-Item -ItemType Directory -Force -Path $ResultsDir | Out-Null

Write-Header "Last Mile Delivery – Benchmark Runner (Windows)"
Write-Info "Kịch bản  : $($Scenarios -join ', ')"
Write-Info "Backends  : $($Targets -join ', ')"
Write-Info "Thư mục KQ: $ResultsDir"

# ── Kiểm tra k6 đã cài chưa ─────────────────────────────────
Write-Step "Kiểm tra môi trường"
try {
    $k6Version = (k6 version 2>&1) | Select-String "k6" | Select-Object -First 1
    Write-OK "k6: $k6Version"
} catch {
    Write-Fail "k6 chưa được cài đặt!"
    Write-Info "Cài đặt: winget install k6"
    exit 1
}

try {
    python --version | Out-Null
    Write-OK "Python: OK"
} catch {
    Write-Fail "Python chưa được cài đặt!"
    exit 1
}

# ── Hàm check backend đang chạy ─────────────────────────────
function Test-Backend($name, $port) {
    try {
        $response = Invoke-WebRequest -Uri "http://localhost:$port/api/v1/map/health" `
                                      -TimeoutSec 5 -ErrorAction Stop
        if ($response.StatusCode -eq 200) {
            Write-OK "$name (port $port): Đang chạy"
            return $true
        }
    } catch {}
    Write-Fail "$name (port $port): KHÔNG PHẢN HỒI"
    return $false
}

# ── Pre-flight: Kiểm tra backends ───────────────────────────
Write-Step "Kiểm tra backends"
$allOk = $true
foreach ($t in $Targets) {
    $port = $PortMap[$t]
    if (-not (Test-Backend $t $port)) { $allOk = $false }
}
if (-not $allOk) {
    Write-Fail "Một hoặc nhiều backend không phản hồi. Khởi động Docker trước:"
    Write-Info "docker-compose -f docker-compose.full.yml up -d"
    exit 1
}

# ── Pre-flight: Health check bằng k6 ────────────────────────
if (-not $SkipHealth) {
    Write-Step "Pre-flight: k6 Health Check (30 giây)"
    $healthOut = "$ResultsDir\health_preflight_$Timestamp.json"
    k6 run --env TARGET=both `
           --out "json=$healthOut" `
           benchmark/k6_health.js
    Write-OK "Health check hoàn tất → $healthOut"
}

# ── Benchmark chính: seed → k6 → lưu ────────────────────────
$totalRuns  = $Scenarios.Count * $Targets.Count
$currentRun = 0

foreach ($scenario in $Scenarios) {

    Write-Header "Kịch bản: $($scenario.ToUpper())"

    # ── Seed data cho kịch bản này ──────────────────────────
    if (-not $SkipSeed) {
        Write-Step "Seed dataset [$scenario]"
        python benchmark/seed_benchmark_data.py --scenario $scenario --no-prompt
        if ($LASTEXITCODE -ne 0) {
            Write-Fail "Seed thất bại cho kịch bản $scenario"
            continue
        }
        Write-OK "Seed hoàn tất"
        # Chờ DB commit và server stabilize
        Write-Info "Chờ 5 giây để hệ thống ổn định..."
        Start-Sleep -Seconds 5
    }

    # ── Chạy k6 cho từng backend ────────────────────────────
    foreach ($target in $Targets) {
        $currentRun++
        Write-Step "[$currentRun/$totalRuns] k6 → TARGET=$target  SCENARIO=$scenario"

        $outFile = "$ResultsDir\${target}_${scenario}_${Timestamp}.json"
        $logFile = "$ResultsDir\${target}_${scenario}_${Timestamp}.log"

        k6 run `
            --env TARGET=$target `
            --env SCENARIO=$scenario `
            --out "json=$outFile" `
            benchmark/k6_routing.js 2>&1 | Tee-Object -FilePath $logFile

        if ($LASTEXITCODE -eq 0) {
            Write-OK "Kết quả lưu tại: $outFile"
        } else {
            Write-Fail "k6 kết thúc với lỗi (exit code $LASTEXITCODE). Xem log: $logFile"
        }

        # Reset orders về PENDING để backend kia test cùng dataset
        if ($Targets.Count -gt 1 -and $target -ne $Targets[-1]) {
            Write-Info "Reset trạng thái orders về PENDING..."
            # FastAPI container có thể chạy lệnh python reset
            docker exec lastmile-fastapi `
                python -c "from app.database.session import SessionLocal; db = SessionLocal(); db.execute('UPDATE orders SET status = ''PENDING'''); db.commit(); db.close()" 2>$null
            Start-Sleep -Seconds 3
        }
    }
}

# ── Tổng kết ─────────────────────────────────────────────────
Write-Header "BENCHMARK HOÀN TẤT"
Write-OK "Tất cả kết quả được lưu tại: $ResultsDir\"
Write-Info ""
Write-Info "Xem biểu đồ tại Grafana   : http://localhost:3000"
Write-Info "Xem metrics tại Prometheus : http://localhost:9090"
Write-Info ""
Write-Info "File kết quả JSON:"
Get-ChildItem "$ResultsDir\*_$Timestamp*.json" | ForEach-Object {
    Write-Info "  - $($_.Name)"
}
