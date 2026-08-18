$ErrorActionPreference = "Stop"

# ============================================================
# run_benchmark.ps1
# Runner benchmark VRP cho FastAPI và Quarkus
#
# Chức năng:
#   1. Seed dataset Small / Medium / Large
#   2. Chạy k6_routing.js
#   3. Test FastAPI và Quarkus
#   4. Reset trạng thái orders giữa hai backend
#   5. Lưu kết quả JSON và log
#
# Chạy:
#   .\benchmark\run_benchmark.ps1
#
# Chỉ chạy Medium:
#   .\benchmark\run_benchmark.ps1 -Scenario medium
#
# Chỉ test FastAPI:
#   .\benchmark\run_benchmark.ps1 -Target fastapi
#
# Chỉ test Quarkus:
#   .\benchmark\run_benchmark.ps1 -Target quarkus
#
# Không seed lại database:
#   .\benchmark\run_benchmark.ps1 -SkipSeed
# ============================================================

param(
    [string]$Scenario = "all",       # all | small | medium | large
    [string]$Target   = "both",      # both | fastapi | quarkus
    [switch]$SkipSeed = $false
)

# ============================================================
# CẤU HÌNH
# ============================================================

$ResultsDir = "benchmark\results"
$ArchiveDir = "$ResultsDir\archive"

$Timestamp = Get-Date -Format "yyyyMMdd_HHmmss"

$Scenarios = if ($Scenario -eq "all") {
    @("small", "medium", "large")
}
else {
    @($Scenario)
}

$Targets = if ($Target -eq "both") {
    @("fastapi", "quarkus")
}
else {
    @($Target)
}

# ============================================================
# HÀM HIỂN THỊ
# ============================================================

function Write-Header($msg) {
    Write-Host ""
    Write-Host ("=" * 60) -ForegroundColor Cyan
    Write-Host "  $msg" -ForegroundColor Cyan
    Write-Host ("=" * 60) -ForegroundColor Cyan
}

function Write-Step($msg) {
    Write-Host ""
    Write-Host ">>> $msg" -ForegroundColor Yellow
}

function Write-OK($msg) {
    Write-Host "  [OK] $msg" -ForegroundColor Green
}

function Write-Fail($msg) {
    Write-Host "  [FAIL] $msg" -ForegroundColor Red
}

function Write-Info($msg) {
    Write-Host "  [i] $msg" -ForegroundColor Gray
}

# ============================================================
# TẠO THƯ MỤC KẾT QUẢ
# ============================================================

New-Item `
    -ItemType Directory `
    -Force `
    -Path $ResultsDir | Out-Null

New-Item `
    -ItemType Directory `
    -Force `
    -Path $ArchiveDir | Out-Null

# Đưa kết quả benchmark cũ vào archive
$oldFiles = Get-ChildItem `
    -Path "$ResultsDir\*" `
    -File `
    -Include "*.json", "*.log"

if ($oldFiles.Count -gt 0) {
    Write-Info "Archive $($oldFiles.Count) file kết quả cũ..."
    $oldFiles | Move-Item `
        -Destination $ArchiveDir `
        -Force
}

# ============================================================
# THÔNG TIN BENCHMARK
# ============================================================

Write-Header "LAST MILE DELIVERY - VRP BENCHMARK"

Write-Info "Scenario : $($Scenarios -join ', ')"
Write-Info "Target   : $($Targets -join ', ')"
Write-Info "Results  : $ResultsDir"

# ============================================================
# KIỂM TRA K6
# ============================================================

Write-Step "Kiểm tra k6"

try {
    $k6Version = k6 version 2>&1 |
        Select-String "k6" |
        Select-Object -First 1

    Write-OK "k6: $k6Version"
}
catch {
    Write-Fail "k6 chưa được cài đặt!"
    Write-Info "Cài đặt: winget install k6"
    exit 1
}

# ============================================================
# KIỂM TRA BACKEND
# ============================================================

function Test-Backend {
    param(
        [string]$Name,
        [int]$Port
    )

    $tcp = New-Object System.Net.Sockets.TcpClient

    try {
        $tcp.Connect("localhost", $Port)

        Write-OK "$Name - port $Port: OK"

        return $true
    }
    catch {
        Write-Fail "$Name - port $Port: NO RESPONSE"

        return $false
    }
    finally {
        if ($tcp) {
            $tcp.Dispose()
        }
    }
}

$PortMap = @{
    fastapi = 8000
    quarkus = 8080
}

Write-Step "Kiểm tra backend"

$allOk = $true

foreach ($target in $Targets) {

    $port = $PortMap[$target]

    if (-not (Test-Backend `
        -Name $target `
        -Port $port)) {

        $allOk = $false
    }
}

if (-not $allOk) {

    Write-Fail "Backend chưa sẵn sàng."

    Write-Info `
        "Hãy khởi động Docker Compose trước khi benchmark."

    exit 1
}

# ============================================================
# BENCHMARK VRP
# ============================================================

$totalRuns = $Scenarios.Count * $Targets.Count
$currentRun = 0

$scenarioIndex = 0

foreach ($scenario in $Scenarios) {

    Write-Header "VRP SCENARIO: $($scenario.ToUpper())"

    # --------------------------------------------------------
    # SEED DATASET
    # --------------------------------------------------------

    if (-not $SkipSeed) {

        Write-Step "Seed dataset [$scenario]"

        python `
            benchmark/seed_benchmark_data.py `
            --scenario $scenario `
            --no-prompt

        if ($LASTEXITCODE -ne 0) {

            Write-Fail `
                "Seed dataset $scenario thất bại."

            exit 1
        }

        Write-OK "Seed dataset $scenario hoàn tất."

        # Chờ hệ thống ổn định
        Start-Sleep -Seconds 5
    }
    else {

        Write-Info `
            "Bỏ qua seed - sử dụng dataset hiện tại."
    }

    # --------------------------------------------------------
    # ĐẢO THỨ TỰ BACKEND
    #
    # Mục đích:
    # Giảm ảnh hưởng của OSRM cache giữa hai backend.
    #
    # Scenario 1:
    #   FastAPI -> Quarkus
    #
    # Scenario 2:
    #   Quarkus -> FastAPI
    # --------------------------------------------------------

    if (
        $Targets.Count -eq 2 `
        -and ($scenarioIndex % 2 -eq 1)
    ) {

        $orderedTargets = @(
            $Targets[1],
            $Targets[0]
        )

    }
    else {

        $orderedTargets = $Targets
    }

    Write-Info `
        "Thứ tự benchmark: $($orderedTargets -join ' -> ')"

    $scenarioIndex++

    # --------------------------------------------------------
    # CHẠY K6
    # --------------------------------------------------------

    foreach ($target in $orderedTargets) {

        $currentRun++

        Write-Step `
            "[$currentRun/$totalRuns] $target - $scenario"

        $logFile = `
            "$ResultsDir\${target}_${scenario}_${Timestamp}.log"

        Write-Info `
            "k6 TARGET=$target SCENARIO=$scenario"

        $oldErrorAction = $ErrorActionPreference

        $ErrorActionPreference = "Continue"

        k6 run `
            --env TARGET=$target `
            --env SCENARIO=$scenario `
            benchmark/k6_routing.js `
            2>&1 |
            Tee-Object -FilePath $logFile

        $exitCode = $LASTEXITCODE

        $ErrorActionPreference = $oldErrorAction

        if ($exitCode -eq 0) {

            Write-OK `
                "Benchmark $target/$scenario hoàn tất."

            Write-Info `
                "Log: $logFile"
        }
        else {

            Write-Fail `
                "k6 thất bại. Exit code: $exitCode"

            Write-Info `
                "Xem log: $logFile"
        }

        # ----------------------------------------------------
        # RESET ORDERS
        #
        # Backend tiếp theo phải sử dụng cùng dataset
        # và trạng thái PENDING ban đầu.
        # ----------------------------------------------------

        if (
            $Targets.Count -eq 2 `
            -and $target -ne $orderedTargets[-1]
        ) {

            Write-Step `
                "Reset orders về trạng thái PENDING"

            docker exec `
                lastmile-postgres `
                psql `
                -U postgres `
                -d lastmile `
                -c "UPDATE orders SET status = 'PENDING'"

            Write-OK "Orders đã được reset."

            # Cho DB connection pool và OSRM ổn định
            Write-Info `
                "Chờ 10 giây trước khi chạy backend tiếp theo..."

            Start-Sleep -Seconds 10
        }
    }
}

# ============================================================
# KẾT THÚC
# ============================================================

Write-Header "VRP BENCHMARK HOÀN TẤT"

Write-OK `
    "Các benchmark Small / Medium / Large đã hoàn thành."

Write-Info ""
Write-Info "Kết quả JSON:"
Write-Info "  $ResultsDir"

Write-Info ""
Write-Info "Prometheus:"
Write-Info "  http://localhost:9090"

Write-Info ""
Write-Info "Grafana:"
Write-Info "  http://localhost:3000"

Write-Info ""
Write-Info "Các file kết quả:"
Get-ChildItem `
    "$ResultsDir\*_$Timestamp*.json" |
    ForEach-Object {
        Write-Info "  - $($_.Name)"
    }