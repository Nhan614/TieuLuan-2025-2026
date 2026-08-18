import http from "k6/http";
import { check } from "k6";
import { Rate } from "k6/metrics";
import { textSummary } from "https://jslib.k6.io/k6-summary/0.0.2/index.js";

const TARGET = __ENV.TARGET || "fastapi";

// Chạy:
// k6 run --env TARGET=fastapi benchmark/k6_api_fixed_rate.js
// k6 run --env TARGET=quarkus benchmark/k6_api_fixed_rate.js

const BASE_URL =
  TARGET === "quarkus"
    ? "http://localhost:8080"
    : "http://localhost:8000";

const errorRate = new Rate("error_rate");

export const options = {
  scenarios: {
    api_fixed_rate: {
      // Duy trì tốc độ request cố định
      executor: "constant-arrival-rate",

      // Mức tải giống nhau cho cả hai backend
      rate: 100,
      timeUnit: "1s",

      // Thời gian kiểm thử
      duration: "30s",

      // Giới hạn VU giống nhau
      preAllocatedVUs: 50,
      maxVUs: 50,
    },
  },

  thresholds: {
    // Ngưỡng tham khảo cho Response Time
    "http_req_duration": ["p(95)<500"],

    // Tỷ lệ lỗi mục tiêu dưới 1%
    "error_rate": ["rate<0.01"],
  },
};

export default function () {
  // ============================================================
  // TEST: GET danh sách depot
  // ============================================================

  const res = http.get(
    `${BASE_URL}/api/v1/depots`,
    {
      headers: {
        "Content-Type": "application/json",
      },
      tags: {
        endpoint: "depots",
      },
    }
  );

  const success = check(res, {
    "depots: status is 200": (r) => r.status === 200,
  });

  errorRate.add(!success);
}

export function handleSummary(data) {
  const ts = new Date()
    .toISOString()
    .replace(/[:.]/g, "-")
    .slice(0, 19);

  const filename =
    `benchmark/results/api_fixed_rate_${TARGET}_${ts}.json`;

  return {
    stdout: textSummary(data, {
      indent: "  ",
      enableColors: true,
    }),

    [filename]: JSON.stringify(data, null, 2),
  };
}