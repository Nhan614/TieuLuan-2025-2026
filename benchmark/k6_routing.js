import http from "k6/http";
import { check, group, sleep } from "k6";
import { Trend, Rate, Counter } from "k6/metrics";
import { textSummary } from "https://jslib.k6.io/k6-summary/0.0.2/index.js";

// ============================================================
// k6 Benchmark Script – Last Mile Delivery VRP
//
// Mục đích: So sánh hiệu năng FastAPI (Python) vs Quarkus (Java)
// khi giải bài toán VRP với các kịch bản tải trọng khác nhau.
//
// Cách chạy:
//   k6 run --env TARGET=fastapi --env SCENARIO=small  benchmark/k6_routing.js
//   k6 run --env TARGET=quarkus --env SCENARIO=medium benchmark/k6_routing.js
//   k6 run --env TARGET=fastapi --env SCENARIO=large  benchmark/k6_routing.js
//
// Hoặc chạy toàn bộ tự động (Windows):
//   .\benchmark\run_benchmark.ps1
//
// Hoặc chạy toàn bộ tự động (Linux/WSL):
//   bash benchmark/run_benchmark.sh
// ============================================================

// ── Cấu hình từ biến môi trường ───────────────────────────
const TARGET = __ENV.TARGET || "fastapi";
const SCENARIO = __ENV.SCENARIO || "small";   // small | medium | large

const BASE_URL =
  TARGET === "quarkus"
    ? "http://localhost:8080"
    : "http://localhost:8000";

// ── Custom Metrics (các chỉ số đặc thù cho luận văn) ──────
// Đo thời gian thuật toán VRP bên trong server (trích từ response JSON)
const solverTimeTrend = new Trend("solver_time_ms", true);
// Đo tổng thời gian HTTP (bao gồm network overhead)
const httpTimeTrend = new Trend("http_total_ms", true);
// Đếm số request thành công / thất bại
const errorRate = new Rate("error_rate");
const successCounter = new Counter("successful_optimizations");

// ── Cấu hình kịch bản tải theo dataset ───────────────────
// Lý do số VUs thấp: /routing/optimize là CPU-bound nặng (giải VRP).
// Mỗi request có thể mất 5–30 giây. Chạy nhiều VUs song song không phản
// ánh thực tế mà chỉ làm OSRM/DB quá tải và cho kết quả lệch.
//
// Iterations đã tăng so với phiên bản cũ để đảm bảo sample size
// đủ lớn cho p95 có ý nghĩa thống kê (cần ít nhất 20 mẫu).
const SCENARIO_CONFIG = {
  small:  { vus: 1, iterations: 20, description: "10 orders / 3 vehicles" },
  medium: { vus: 3, iterations: 10, description: "50 orders / 8 vehicles" },   // 3×10=30 mẫu
  large:  { vus: 2, iterations: 15, description: "200 orders / 30 vehicles" }, // 2×15=30 mẫu
};

const cfg = SCENARIO_CONFIG[SCENARIO] || SCENARIO_CONFIG.small;

export const options = {
  vus: cfg.vus,
  iterations: cfg.vus * cfg.iterations,  // tổng iterations = vus × iterations/vu

  thresholds: {
    // ── Ngưỡng thời gian HTTP tổng ─────────────────────────
    // VRP nặng, ngưỡng đặt 60s là phù hợp thực tế
    "http_req_duration{endpoint:optimize}": ["p(95)<60000"],
    // Health check phải rất nhanh
    "http_req_duration{endpoint:health}": ["p(95)<1000"],

    // ── Ngưỡng solver time (chỉ số chính trong luận văn) ──
    // Thời gian thuật toán VRP nên < 30s
    "solver_time_ms": ["p(95)<30000", "avg<15000"],

    // ── Tỉ lệ lỗi ──────────────────────────────────────────
    "error_rate": ["rate<0.05"],  // < 5%
  },
};

// ── Warm-up Phase (chạy 1 lần trước khi đo chính thức) ────
// Mục đích: Làm nóng JVM JIT compiler (Quarkus) và OSRM route cache.
// Không ảnh hưởng đến metrics chính vì setup() không được tính vào
// các thresholds hay custom metrics.
export function setup() {
  console.log(`[SETUP] Warm-up ${TARGET.toUpperCase()} – gửi 2 request để khởi động JIT/cache...`);
  for (let i = 0; i < 2; i++) {
    const r = http.post(
      `${BASE_URL}/api/v1/routing/optimize?include_geometry=false`,
      null,
      { headers: HEADERS, timeout: "120s" }
    );
    console.log(`[SETUP] Warm-up #${i + 1}: status=${r.status}, duration=${r.timings.duration.toFixed(0)}ms`);
    sleep(1);
  }
  console.log(`[SETUP] Warm-up hoàn tất. Bắt đầu đo chính thức...`);
}

// ── Headers ───────────────────────────────────────────────
const HEADERS = { "Content-Type": "application/json" };

// ── Test Function Chính ───────────────────────────────────
export default function () {
  group(`[${TARGET.toUpperCase()}] Health Check`, function () {
    const res = http.get(`${BASE_URL}/api/v1/map/health`, {
      headers: HEADERS,
      timeout: "5s",
      tags: { endpoint: "health" },
    });

    check(res, {
      "health: status 200": (r) => r.status === 200,
      "health: osrm ok": (r) => {
        try {
          const b = JSON.parse(r.body);
          return b.data?.osrm === true || b.data?.success === true;
        } catch { return false; }
      },
    });
  });

  group(`[${TARGET.toUpperCase()}] VRP Optimize — ${SCENARIO.toUpperCase()}`, function () {
    const res = http.post(
      `${BASE_URL}/api/v1/routing/optimize?include_geometry=false`,
      null,
      {
        headers: HEADERS,
        timeout: "120s",
        tags: { endpoint: "optimize" },
      }
    );

    // ── Ghi response time tổng ─────────────────────────────
    httpTimeTrend.add(res.timings.duration);

    // ── Parse response ────────────────────────────────────
    let body = null;
    try {
      body = JSON.parse(res.body);
    } catch (_) { /* body parse lỗi – sẽ bị bắt ở checks */ }

    // ── Normalize response: hỗ trợ 2 format ─────────────
    // FastAPI : { status, message, data: { routes, benchmark, ... } }
    // Quarkus : { routes, benchmark, summary, unassigned_orders }  (không wrapper)
    const payload = (body?.data !== undefined) ? body.data : body;

    // ── Kiểm tra kết quả ─────────────────────────────────
    const success = check(res, {
      "optimize: status 200":      (r) => r.status === 200,
      "optimize: has payload":     (_) => payload !== null && payload !== undefined,
      "optimize: has routes":      (_) => Array.isArray(payload?.routes),
      "optimize: routes not empty":(_) => (payload?.routes?.length ?? 0) > 0,
      "optimize: has benchmark":   (_) => payload?.benchmark !== undefined,
      "optimize: has execution_ms":(_) => typeof payload?.benchmark?.execution_time_ms === "number",
    });

    errorRate.add(!success);

    // ── Ghi solver time từ response (metric quan trọng nhất) ──
    if (payload?.benchmark?.execution_time_ms !== undefined) {
      solverTimeTrend.add(payload.benchmark.execution_time_ms);
      successCounter.add(1);

      // Log mỗi lần để dễ debug
      console.log(
        `[${TARGET.toUpperCase()}][${SCENARIO}]` +
        ` solver=${payload.benchmark.execution_time_ms.toFixed(0)}ms` +
        ` routes=${payload.routes?.length ?? 0}` +
        ` orders=${payload.summary?.order_count ?? "?"}` +
        ` unassigned=${(payload.unassigned_orders ?? payload.summary?.unassigned_count) ?? 0}`
      );
    }
  });
}

// ── Summary Handler ────────────────────────────────────────
// Lưu kết quả ra file JSON và in summary ra console
export function handleSummary(data) {
  const ts = new Date().toISOString().replace(/[:.]/g, "-").slice(0, 19);
  const filename = `benchmark/results/${TARGET}_${SCENARIO}_${ts}.json`;

  return {
    stdout: textSummary(data, { indent: "  ", enableColors: true }),
    [filename]: JSON.stringify(data, null, 2),
  };
}
