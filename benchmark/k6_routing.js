import http from "k6/http";
import { check, group } from "k6";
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
const TARGET   = __ENV.TARGET   || "fastapi";
const SCENARIO = __ENV.SCENARIO || "small";   // small | medium | large

const BASE_URL =
  TARGET === "quarkus"
    ? "http://localhost:8080"
    : "http://localhost:8000";

// ── Custom Metrics (các chỉ số đặc thù cho luận văn) ──────
// Đo thời gian thuật toán VRP bên trong server (trích từ response JSON)
const solverTimeTrend  = new Trend("solver_time_ms",   true);
// Đo tổng thời gian HTTP (bao gồm network overhead)
const httpTimeTrend    = new Trend("http_total_ms",    true);
// Đếm số request thành công / thất bại
const errorRate        = new Rate("error_rate");
const successCounter   = new Counter("successful_optimizations");

// ── Cấu hình kịch bản tải theo dataset ───────────────────
// Lý do số VUs thấp: /routing/optimize là CPU-bound nặng (giải VRP).
// Mỗi request có thể mất 5–30 giây. Chạy nhiều VUs song song không phản
// ánh thực tế mà chỉ làm OSRM/DB quá tải và cho kết quả lệch.
const SCENARIO_CONFIG = {
  small:  { vus: 1, iterations: 5,  description: "10 orders / 3 vehicles" },
  medium: { vus: 3, iterations: 5,  description: "50 orders / 8 vehicles" },
  large:  { vus: 5, iterations: 5,  description: "100 orders / 15 vehicles" },
};

const cfg = SCENARIO_CONFIG[SCENARIO] || SCENARIO_CONFIG.small;

export const options = {
  vus:        cfg.vus,
  iterations: cfg.vus * cfg.iterations,  // mỗi VU chạy iterations lần
  timeout:    "300s",                    // timeout toàn bộ test

  thresholds: {
    // ── Ngưỡng thời gian HTTP tổng ─────────────────────────
    // VRP nặng, ngưỡng đặt 60s là phù hợp thực tế
    "http_req_duration{endpoint:optimize}": ["p(95)<60000"],
    // Health check phải rất nhanh
    "http_req_duration{endpoint:health}":   ["p(95)<1000"],

    // ── Ngưỡng solver time (chỉ số chính trong luận văn) ──
    // Thời gian thuật toán VRP nên < 30s
    "solver_time_ms": ["p(95)<30000", "avg<15000"],

    // ── Tỉ lệ lỗi ──────────────────────────────────────────
    "error_rate": ["rate<0.05"],  // < 5%
  },
};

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
      "health: osrm ok":    (r) => {
        try {
          const b = JSON.parse(r.body);
          return b.data?.osrm === true || b.data?.success === true;
        } catch { return false; }
      },
    });
  });

  group(`[${TARGET.toUpperCase()}] VRP Optimize — ${SCENARIO.toUpperCase()}`, function () {
    const res = http.post(
      `${BASE_URL}/api/v1/routing/optimize`,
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

    // ── Kiểm tra kết quả ─────────────────────────────────
    // Lưu ý: API wrapper có dạng { status, message, data: { routes, benchmark, ... } }
    const success = check(res, {
      "optimize: status 200":        (r) => r.status === 200,
      "optimize: has data":          (_) => body !== null && body.data !== undefined,
      "optimize: has routes":        (_) => Array.isArray(body?.data?.routes),
      "optimize: routes not empty":  (_) => (body?.data?.routes?.length ?? 0) > 0,
      "optimize: has benchmark":     (_) => body?.data?.benchmark !== undefined,
      "optimize: has execution_ms":  (_) => typeof body?.data?.benchmark?.execution_time_ms === "number",
    });

    errorRate.add(!success);

    // ── Ghi solver time từ response (metric quan trọng nhất) ──
    if (body?.data?.benchmark?.execution_time_ms !== undefined) {
      solverTimeTrend.add(body.data.benchmark.execution_time_ms);
      successCounter.add(1);
    }
  });
}

// ── Summary Handler ────────────────────────────────────────
// Lưu kết quả ra file JSON và in summary ra console
export function handleSummary(data) {
  const ts = new Date().toISOString().replace(/[:.]/g, "-").slice(0, 19);
  const filename = `benchmark/results/${TARGET}_${SCENARIO}_${ts}.json`;

  return {
    stdout:      textSummary(data, { indent: "  ", enableColors: true }),
    [filename]:  JSON.stringify(data, null, 2),
  };
}
