#!/bin/bash
# ============================================================
# run_benchmark.sh – Linux/WSL Benchmark Runner
#
# Chạy toàn bộ benchmark tự động: seed data -> k6 -> lưu kết quả
#
# Yêu cầu:
#   - k6 đã được cài đặt (https://k6.io/docs/get-started/installation/)
#   - Python + psycopg2-binary: pip install psycopg2-binary
#   - Docker containers đang chạy
#
# Cách chạy (từ thư mục gốc dự án):
#   bash benchmark/run_benchmark.sh
#
# Tùy chọn:
#   SCENARIO=medium bash benchmark/run_benchmark.sh   # Chỉ chạy 1 kịch bản
#   TARGET=fastapi  bash benchmark/run_benchmark.sh   # Chỉ test 1 backend
#   SKIP_HEALTH=1   bash benchmark/run_benchmark.sh   # Bỏ qua health check
# ============================================================

set -euo pipefail

# ── Cấu hình ─────────────────────────────────────────────────
RESULTS_DIR="benchmark/results"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
SCENARIO="${SCENARIO:-all}"     # all | small | medium | large
TARGET="${TARGET:-both}"        # both | fastapi | quarkus
SKIP_HEALTH="${SKIP_HEALTH:-0}"
SKIP_SEED="${SKIP_SEED:-0}"

mkdir -p "$RESULTS_DIR"

# ── Màu terminal ─────────────────────────────────────────────
RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'
CYAN='\033[0;36m'; GRAY='\033[0;37m'; NC='\033[0m'

header()  { echo -e "\n${CYAN}$('='*60 2>/dev/null || printf '=%.0s' {1..60})\n  $1\n$('='*60 2>/dev/null || printf '=%.0s' {1..60})${NC}"; }
step()    { echo -e "\n${YELLOW}>>> $1${NC}"; }
ok()      { echo -e "  ${GREEN}✅ $1${NC}"; }
fail()    { echo -e "  ${RED}❌ $1${NC}"; }
info()    { echo -e "  ${GRAY}ℹ  $1${NC}"; }

# ── Resolve scenarios & targets ───────────────────────────────
if [ "$SCENARIO" = "all" ]; then
    SCENARIOS=("small" "medium" "large")
else
    SCENARIOS=("$SCENARIO")
fi

if [ "$TARGET" = "both" ]; then
    TARGETS=("fastapi" "quarkus")
else
    TARGETS=("$TARGET")
fi

header "Last Mile Delivery – Benchmark Runner (Linux/WSL)"
info "Kịch bản  : ${SCENARIOS[*]}"
info "Backends  : ${TARGETS[*]}"
info "Thư mục KQ: $RESULTS_DIR"

# ── Kiểm tra k6 ─────────────────────────────────────────────
step "Kiểm tra môi trường"
if ! command -v k6 &>/dev/null; then
    fail "k6 chưa được cài đặt. Xem: https://k6.io/docs/get-started/installation/"
    exit 1
fi
ok "k6: $(k6 version 2>&1 | head -1)"

if ! command -v python3 &>/dev/null && ! command -v python &>/dev/null; then
    fail "Python chưa được cài đặt."
    exit 1
fi
PYTHON_CMD=$(command -v python3 || command -v python)
ok "Python: $($PYTHON_CMD --version 2>&1)"

# ── Hàm kiểm tra backend ─────────────────────────────────────
check_backend() {
    local name=$1; local port=$2
    if curl -sf --max-time 5 "http://localhost:${port}/api/v1/map/health" > /dev/null 2>&1; then
        ok "$name (port $port): Đang chạy"
        return 0
    else
        fail "$name (port $port): KHÔNG PHẢN HỒI"
        return 1
    fi
}

# ── Pre-flight: Kiểm tra backends ────────────────────────────
step "Kiểm tra backends"
all_ok=true
for t in "${TARGETS[@]}"; do
    port=$([ "$t" = "fastapi" ] && echo 8000 || echo 8080)
    check_backend "$t" "$port" || all_ok=false
done

if [ "$all_ok" = false ]; then
    fail "Một hoặc nhiều backend không phản hồi. Khởi động Docker trước:"
    info "docker-compose -f docker-compose.full.yml up -d"
    exit 1
fi

# ── Pre-flight: Health check bằng k6 ─────────────────────────
if [ "$SKIP_HEALTH" = "0" ]; then
    step "Pre-flight: k6 Health Check (30 giây)"
    health_out="${RESULTS_DIR}/health_preflight_${TIMESTAMP}.json"
    k6 run --env TARGET=both \
           --out "json=${health_out}" \
           benchmark/k6_health.js
    ok "Health check hoàn tất → $health_out"
fi

# ── Benchmark chính ───────────────────────────────────────────
total_runs=$(( ${#SCENARIOS[@]} * ${#TARGETS[@]} ))
current_run=0

for scenario in "${SCENARIOS[@]}"; do

    header "Kịch bản: ${scenario^^}"

    # ── Seed data ─────────────────────────────────────────────
    if [ "$SKIP_SEED" = "0" ]; then
        step "Seed dataset [$scenario]"
        $PYTHON_CMD benchmark/seed_benchmark_data.py --scenario "$scenario" --no-prompt
        ok "Seed hoàn tất"
        info "Chờ 5 giây để hệ thống ổn định..."
        sleep 5
    fi

    # ── Chạy k6 cho từng backend ──────────────────────────────
    for target in "${TARGETS[@]}"; do
        current_run=$((current_run + 1))
        step "[$current_run/$total_runs] k6 → TARGET=$target  SCENARIO=$scenario"

        out_file="${RESULTS_DIR}/${target}_${scenario}_${TIMESTAMP}.json"
        log_file="${RESULTS_DIR}/${target}_${scenario}_${TIMESTAMP}.log"

        k6 run \
            --env TARGET="$target" \
            --env SCENARIO="$scenario" \
            --out "json=${out_file}" \
            benchmark/k6_routing.js 2>&1 | tee "$log_file"

        if [ $? -eq 0 ]; then
            ok "Kết quả lưu tại: $out_file"
        else
            fail "k6 kết thúc với lỗi. Xem log: $log_file"
        fi

        # Reset orders về PENDING trước khi backend kia test cùng dataset
        if [ ${#TARGETS[@]} -gt 1 ] && [ "$target" != "${TARGETS[-1]}" ]; then
            info "Reset trạng thái orders về PENDING..."
            docker exec lastmile-fastapi \
                python -c "from app.database.session import SessionLocal; db=SessionLocal(); db.execute(\"UPDATE orders SET status='PENDING'\"); db.commit(); db.close()" 2>/dev/null || true
            sleep 3
        fi
    done
done

# ── Tổng kết ─────────────────────────────────────────────────
header "BENCHMARK HOÀN TẤT"
ok "Tất cả kết quả được lưu tại: $RESULTS_DIR/"
info ""
info "Xem biểu đồ tại Grafana   : http://localhost:3000"
info "Xem metrics tại Prometheus : http://localhost:9090"
info ""
info "File kết quả JSON:"
for f in "${RESULTS_DIR}"/*_"${TIMESTAMP}"*.json; do
    info "  - $(basename "$f")"
done
