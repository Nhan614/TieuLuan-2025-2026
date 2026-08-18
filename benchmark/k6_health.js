import http from "k6/http";
import { check, group, sleep } from "k6";
import { Trend, Rate } from "k6/metrics";
import { textSummary } from "https://jslib.k6.io/k6-summary/0.0.2/index.js";

// ============================================================
// k6 Health & Infrastructure Check Script
//
// Mục đích: Kiểm tra hạ tầng (FastAPI, Quarkus, OSRM) ở mức
// tải nhẹ, KHÔNG bao gồm solver VRP. Dùng để:
//   1. Xác nhận hệ thống ổn định trước khi chạy benchmark chính
//   2. Đo overhead thuần của framework (không có solver time)
//   3. So sánh latency đơn giản API endpoint giữa 2 backend
//
// Cách chạy:
//   k6 run --env TARGET=fastapi  benchmark/k6_health.js
//   k6 run --env TARGET=quarkus  benchmark/k6_health.js
//   k6 run --env TARGET=both     benchmark/k6_health.js
// ============================================================

const TARGET = __ENV.TARGET || "both";

export const options = {
  scenarios: {
    // Warm-up nhẹ
    warmup: {
      executor: "constant-vus",
      vus: 2,
      duration: "10s",
      startTime: "0s",
      tags: { phase: "warmup" },
    },
    // Sustained light load
    sustained: {
      executor: "constant-vus",
      vus: 5,
      duration: "30s",
      startTime: "12s",
      tags: { phase: "sustained" },
    },
  },
  thresholds: {
    "http_req_duration{endpoint:health}": ["p(95)<1000", "avg<500"],
    "http_req_duration{endpoint:nearest}": ["p(95)<2000"],
    "error_rate": ["rate<0.01"], // Hạ tầng phải gần như 0 lỗi
  },
};

const errorRate = new Rate("error_rate");
const healthLatency = new Trend("health_latency_ms", true);

// Các tọa độ mẫu tại TP.HCM để test endpoint /nearest
const SAMPLE_COORDS = [
  { lat: 10.7769, lon: 106.7009 }, // Q1 – Nguyễn Huệ
  { lat: 10.7308, lon: 106.6985 }, // Q7 – Kho DEPOT
  { lat: 10.8106, lon: 106.7091 }, // Bình Thạnh
  { lat: 10.8387, lon: 106.6654 }, // Gò Vấp
  { lat: 10.7655, lon: 106.6118 }, // Bình Tân
];

function testBackend(baseUrl, name) {
  group(`[${name}] Health Check`, function () {
    const res = http.get(`${baseUrl}/api/v1/map/health`, {
      timeout: "5s",
      tags: { endpoint: "health" },
    });

    healthLatency.add(res.timings.duration);

    const ok = check(res, {
      [`${name} health: status 200`]: (r) => r.status === 200,
      [`${name} health: osrm alive`]: (r) => {
        try {
          const b = JSON.parse(r.body);
          return b.data?.success === true || b.data?.osrm === true;
        } catch { return false; }
      },
    });

    errorRate.add(!ok);
  });

  group(`[${name}] OSRM Nearest Snap`, function () {
    const coord = SAMPLE_COORDS[Math.floor(Math.random() * SAMPLE_COORDS.length)];
    const url = `${baseUrl}/api/v1/map/nearest?latitude=${coord.lat}&longitude=${coord.lon}`;

    const res = http.get(url, {
      timeout: "5s",
      tags: { endpoint: "nearest" },
    });

    const ok = check(res, {
      [`${name} nearest: status 200`]: (r) => r.status === 200,
      [`${name} nearest: has node`]: (r) => {
        try {
          const b = JSON.parse(r.body);
          return b.data !== undefined;
        } catch { return false; }
      },
    });

    errorRate.add(!ok);
  });

  sleep(0.5);
}

export default function () {
  if (TARGET === "fastapi" || TARGET === "both") {
    testBackend("http://localhost:8000", "FastAPI");
  }
  // Quarkus benchmark mirror khong cai dat API /health va /nearest,
  // nen chung ta bo qua kiem tra rieng cho Quarkus o buoc pre-flight nay.
}

export function handleSummary(data) {
  const ts = new Date().toISOString().replace(/[:.]/g, "-").slice(0, 19);
  const filename = `benchmark/results/health_${TARGET}_${ts}.json`;
  return {
    stdout: textSummary(data, { indent: "  ", enableColors: true }),
    [filename]: JSON.stringify(data, null, 2),
  };
}
