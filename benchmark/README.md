# Benchmark – Hướng Dẫn Chạy k6 Load Testing

Bộ benchmark này so sánh hiệu năng **FastAPI (Python)** vs **Quarkus (Java)** khi giải bài toán **VRP (Vehicle Routing Problem)** – tối ưu lộ trình giao hàng Last-Mile tại TP.HCM.

---

## Cấu trúc thư mục

```
benchmark/
├── k6_routing.js          # Script benchmark chính (VRP optimize)
├── k6_health.js           # Script kiểm tra hạ tầng (health check nhẹ)
├── seed_benchmark_data.py # Script seed dữ liệu thực nghiệm
├── run_benchmark.ps1      # Runner tự động – Windows PowerShell
├── run_benchmark.sh       # Runner tự động – Linux / WSL
└── results/               # Kết quả JSON lưu tự động sau mỗi lần chạy
```

---

## Yêu cầu cài đặt

### 1. k6
```bash
# Windows (winget):
winget install k6

# Windows (Chocolatey):
choco install k6

# Linux / WSL:
sudo gpg -k && sudo gpg --no-default-keyring --keyring /usr/share/keyrings/k6-archive-keyring.gpg --keyserver hkp://keyserver.ubuntu.com:80 --recv-keys C5AD17C747E3415A3642D57D77C6C491D6AC1D69
echo "deb [signed-by=/usr/share/keyrings/k6-archive-keyring.gpg] https://dl.k6.io/deb stable main" | sudo tee /etc/apt/sources.list.d/k6.list
sudo apt-get update && sudo apt-get install k6
```

### 2. Thư viện Python cho seed script
```bash
pip install psycopg2-binary faker
```

---

## Thứ tự thực hiện

### Bước 1: Khởi động toàn bộ hệ thống
```bash
cd d:\WorkSpace\TL
docker-compose -f docker-compose.full.yml up -d --build
```
Chờ ~2–3 phút để tất cả container ổn định.

---

### Bước 2: Chạy Benchmark

#### Cách 1 – Tự động hoàn toàn (Khuyến nghị)

**Windows (PowerShell):**
```powershell
# Chạy đầy đủ 3 kịch bản × 2 backend = 6 lần đo
.\benchmark\run_benchmark.ps1

# Chỉ chạy kịch bản medium
.\benchmark\run_benchmark.ps1 -Scenario medium

# Chỉ test FastAPI
.\benchmark\run_benchmark.ps1 -Target fastapi -Scenario large
```

**Linux / WSL:**
```bash
bash benchmark/run_benchmark.sh

# Tùy chỉnh qua biến môi trường:
SCENARIO=medium bash benchmark/run_benchmark.sh
TARGET=fastapi  SCENARIO=large bash benchmark/run_benchmark.sh
```

#### Cách 2 – Thủ công từng bước

```bash
# Bước 2a: Seed dữ liệu kịch bản muốn test
python benchmark/seed_benchmark_data.py --scenario small   # 10 orders, 3 vehicles
python benchmark/seed_benchmark_data.py --scenario medium  # 50 orders, 8 vehicles
python benchmark/seed_benchmark_data.py --scenario large   # 100 orders, 15 vehicles

# Bước 2b: Chạy health check trước (khuyến nghị)
k6 run --env TARGET=both benchmark/k6_health.js

# Bước 2c: Chạy benchmark chính
k6 run --env TARGET=fastapi --env SCENARIO=small  benchmark/k6_routing.js
k6 run --env TARGET=quarkus --env SCENARIO=small  benchmark/k6_routing.js
```

---

## Các chỉ số thu thập

### Từ k6 output (chỉ số chính trong luận văn)

| Chỉ số | Ý nghĩa |
|--------|---------|
| `solver_time_ms` (avg, p95) | ⭐ **Quan trọng nhất** – Thời gian thuật toán VRP bên trong server |
| `http_req_duration` (avg, p95) | Tổng thời gian HTTP (solver + network overhead) |
| `http_reqs` (rate, count) | Số request / giây, tổng số request |
| `error_rate` | Tỉ lệ request thất bại |

### Từ Prometheus + Grafana (chỉ số hạ tầng)

| Chỉ số | Nguồn | Metric Prometheus |
|--------|-------|-------------------|
| CPU Usage | Grafana | `rate(process_cpu_seconds_total[1m])` |
| Memory (Heap) | Grafana | `process_resident_memory_bytes` |
| Request Rate | Prometheus | `http_server_requests_seconds_count` (Quarkus) |

---

## Kịch bản thực nghiệm

| Kịch bản | Dataset | VUs | Lặp/VU | Ghi chú |
|----------|---------|-----|--------|---------|
| **small** | 10 orders / 3 xe | 1 | 5 | Warm-up, solver nhanh |
| **medium** | 50 orders / 8 xe | 3 | 5 | Tải vừa, thực tế nhất |
| **large** | 100 orders / 15 xe | 5 | 5 | Tải nặng, stress test |

> **Lưu ý:** Chạy **mỗi kịch bản 3 lần** và lấy giá trị trung bình để kết quả ổn định hơn.

---

## Xem kết quả

| Công cụ | URL | Mục đích |
|---------|-----|---------|
| **Grafana** | http://localhost:3000 | Dashboard CPU, Memory, Request Rate |
| **Prometheus** | http://localhost:9090 | Query metrics trực tiếp |
| **FastAPI Swagger** | http://localhost:8000/docs | Test API thủ công |
| **Quarkus Swagger** | http://localhost:8080/swagger-ui | Test API thủ công |

Kết quả JSON lưu tại: `benchmark/results/<target>_<scenario>_<timestamp>.json`
