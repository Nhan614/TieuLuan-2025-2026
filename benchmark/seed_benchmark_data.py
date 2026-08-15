"""
seed_benchmark_data.py
────────────────────────────────────────────────────────────────
Script tạo dữ liệu thực nghiệm cho Benchmark Last-Mile Delivery.

Tạo ra 3 bộ dataset có kích thước khác nhau:
  - small:  10 orders,  3 vehicles
  - medium: 50 orders,  8 vehicles
  - large:  100 orders, 15 vehicles

Cách chạy:
  # Seed 1 kịch bản cụ thể (dùng trong script tự động):
  python benchmark/seed_benchmark_data.py --scenario small
  python benchmark/seed_benchmark_data.py --scenario medium
  python benchmark/seed_benchmark_data.py --scenario large

  # Seed tất cả (hỏi lần lượt từng kịch bản):
  python benchmark/seed_benchmark_data.py --all

  # Seed tất cả không hỏi (fully automated):
  python benchmark/seed_benchmark_data.py --all --no-prompt
────────────────────────────────────────────────────────────────
"""

import argparse
import random
import sys
import os

# ── Hỗ trợ chạy từ thư mục gốc hoặc từ thư mục benchmark ──
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

try:
    import psycopg2
except ImportError:
    print("❌ Thiếu thư viện psycopg2. Cài đặt bằng:")
    print("   pip install psycopg2-binary")
    sys.exit(1)

# ── Cấu hình kết nối DB ─────────────────────────────────────
DB_CONFIG = {
    "host":     os.getenv("DB_HOST",     "localhost"),
    "port":     int(os.getenv("DB_PORT", "5432")),
    "dbname":   os.getenv("DB_NAME",     "lastmile"),
    "user":     os.getenv("DB_USER",     "postgres"),
    "password": os.getenv("DB_PASSWORD", "123456"),
}

# ── Khu vực TP.HCM (bounding box) ────────────────────────────
# Dùng các cụm có trọng số để mô phỏng thực tế mật độ giao hàng
CLUSTERS = [
    {"center": (10.7769, 106.7009), "weight": 25, "sigma": 0.005},  # Q1
    {"center": (10.7868, 106.6901), "weight": 20, "sigma": 0.006},  # Q3
    {"center": (10.8106, 106.7091), "weight": 18, "sigma": 0.008},  # Bình Thạnh
    {"center": (10.7298, 106.7218), "weight": 15, "sigma": 0.009},  # Q7
    {"center": (10.8387, 106.6654), "weight": 12, "sigma": 0.010},  # Gò Vấp
    {"center": (10.8015, 106.6520), "weight": 10, "sigma": 0.009},  # Tân Bình
]

SAMPLE_ADDRESSES = [
    "123 Lê Lợi, Quận 1",      "456 Nguyễn Huệ, Quận 1",
    "789 Đồng Khởi, Quận 1",   "12 Hai Bà Trưng, Quận 3",
    "34 Lý Tự Trọng, Quận 1",  "56 Đinh Tiên Hoàng, Quận 1",
    "78 Điện Biên Phủ, Quận 3","90 Nguyễn Thị Minh Khai, Quận 3",
    "11 Nguyễn Văn Linh, Quận 7", "22 Phạm Hùng, Quận 8",
    "33 Cách Mạng Tháng 8, Q3",  "44 Hoàng Văn Thụ, Tân Bình",
]

VEHICLE_CONFIGS = {
    "MOTORBIKE": {"capacity": 60,   "gross_weight": 200,  "speed": 35, "max_volume": 0.5},
    "VAN":       {"capacity": 400,  "gross_weight": 3500, "speed": 45, "max_volume": 3.0},
    "TRUCK":     {"capacity": 1500, "gross_weight": 10000,"speed": 35, "max_volume": 10.0},
}

# Phân bổ loại xe thực tế: 70% Xe máy, 20% Van, 10% Xe tải
VEHICLE_TYPE_DISTRIBUTION = (
    ["MOTORBIKE"] * 7 + ["VAN"] * 2 + ["TRUCK"] * 1
)

SCENARIOS = {
    "small":  {"orders": 10,  "vehicles": 3},
    "medium": {"orders": 50,  "vehicles": 8},
    "large":  {"orders": 200, "vehicles": 30},
}

# ── Helpers ──────────────────────────────────────────────────
def random_location():
    cluster = random.choices(
        CLUSTERS,
        weights=[c["weight"] for c in CLUSTERS],
        k=1
    )[0]
    lat = round(cluster["center"][0] + random.gauss(0, cluster["sigma"]), 6)
    lon = round(cluster["center"][1] + random.gauss(0, cluster["sigma"]), 6)
    return lat, lon

def random_time_window():
    """Time window thực tế theo ca làm việc."""
    slots = [
        (420,  720),  # 07:00–12:00 (Ca sáng)
        (780, 1080),  # 13:00–18:00 (Ca chiều)
        (420, 1080),  # 07:00–18:00 (Cả ngày)
    ]
    weights = [40, 40, 20]
    begin, end = random.choices(slots, weights=weights, k=1)[0]
    start  = random.randint(begin, end - 120)
    finish = min(start + random.randint(120, 240), end)
    return start, finish

# ── Seed Logic ───────────────────────────────────────────────
def seed_data(conn, scenario_name: str, num_orders: int, num_vehicles: int):
    cur = conn.cursor()
    print(f"\n{'─'*60}")
    print(f"  📦 Seeding [{scenario_name.upper()}]: {num_orders} orders, {num_vehicles} vehicles")
    print(f"{'─'*60}")

    # Xóa Orders & Vehicles cũ, giữ nguyên Depot & Restrictions
    cur.execute("DELETE FROM route_details")
    cur.execute("DELETE FROM routes")
    cur.execute("DELETE FROM orders")
    cur.execute("DELETE FROM vehicles")
    conn.commit()

    # Lấy depot_id từ depot đang có
    cur.execute("SELECT id FROM depots WHERE is_active = 1 LIMIT 1")
    row = cur.fetchone()
    if not row:
        print("  ❌ Không tìm thấy Depot đang hoạt động. Hãy seed depot trước.")
        cur.close()
        return

    depot_id = row[0]

    # ── Seed Vehicles ────────────────────────────────────────
    for i in range(num_vehicles):
        vtype = VEHICLE_TYPE_DISTRIBUTION[i % len(VEHICLE_TYPE_DISTRIBUTION)]
        cfg   = VEHICLE_CONFIGS[vtype]
        code  = f"VEH-{scenario_name.upper()}-{i+1:03d}"

        cur.execute("""
            INSERT INTO vehicles (
                code, name, vehicle_type, capacity, gross_weight,
                max_volume,
                average_speed, working_start, working_end, is_active, depot_id
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, 420, 1260, 1, %s)
        """, (
            code,
            f"Xe {vtype.capitalize()} #{i+1:03d}",
            vtype,
            cfg["capacity"],
            cfg["gross_weight"],
            cfg["max_volume"],
            cfg["speed"],
            depot_id,
        ))

    motorbike_cnt = sum(1 for i in range(num_vehicles) if VEHICLE_TYPE_DISTRIBUTION[i % len(VEHICLE_TYPE_DISTRIBUTION)] == "MOTORBIKE")
    van_cnt       = sum(1 for i in range(num_vehicles) if VEHICLE_TYPE_DISTRIBUTION[i % len(VEHICLE_TYPE_DISTRIBUTION)] == "VAN")
    truck_cnt     = num_vehicles - motorbike_cnt - van_cnt
    print(f"  ✓ Vehicles: {num_vehicles} (Motorbike={motorbike_cnt}, Van={van_cnt}, Truck={truck_cnt})")

    # ── Seed Orders ──────────────────────────────────────────
    for i in range(num_orders):
        code     = f"ORD-{scenario_name.upper()}-{i+1:04d}"
        lat, lon = random_location()
        demand   = random.choices([1, 2, 3, 5, 8, 15, 30], weights=[30, 25, 20, 10, 8, 5, 2])[0]
        volume   = round(random.uniform(0.01, 0.5), 2)
        svc_time = random.choices([5, 10, 15], weights=[60, 30, 10])[0]
        tw_start, tw_end = random_time_window()
        address  = random.choice(SAMPLE_ADDRESSES)

        cur.execute("""
            INSERT INTO orders (
                code, customer_name, customer_phone, address,
                latitude, longitude, demand, volume, service_time,
                time_window_start, time_window_end, status, priority
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'PENDING', 1)
        """, (
            code,
            f"Khách hàng {i+1:04d}",
            f"09{random.randint(10000000, 99999999)}",
            address,
            lat, lon,
            demand, volume, svc_time,
            tw_start, tw_end,
        ))

    print(f"  ✓ Orders: {num_orders} (trải đều TP.HCM theo phân cụm mật độ thực tế)")

    conn.commit()
    cur.close()
    print(f"  ✅ Seed [{scenario_name.upper()}] hoàn tất!\n")


# ── Entry Point ───────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser(
        description="Seed benchmark data cho Last Mile Delivery"
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument(
        "--scenario",
        choices=["small", "medium", "large"],
        help="Seed 1 kịch bản cụ thể"
    )
    group.add_argument(
        "--all",
        action="store_true",
        help="Seed tất cả 3 kịch bản"
    )
    parser.add_argument(
        "--no-prompt",
        action="store_true",
        help="Không hỏi xác nhận (dùng trong script tự động)"
    )

    args = parser.parse_args()

    print("\n🔌 Kết nối PostgreSQL...")
    try:
        conn = psycopg2.connect(**DB_CONFIG)
    except Exception as e:
        print(f"❌ Kết nối thất bại: {e}")
        print("   Kiểm tra lại DB_CONFIG hoặc đảm bảo container postgres đang chạy.")
        sys.exit(1)

    print("✅ Kết nối thành công!\n")

    scenarios_to_run = []
    if args.scenario:
        scenarios_to_run = [args.scenario]
    elif args.all:
        scenarios_to_run = ["small", "medium", "large"]

    for scenario_name in scenarios_to_run:
        cfg = SCENARIOS[scenario_name]
        if not args.no_prompt:
            input(f"Nhấn ENTER để seed [{scenario_name}] ({cfg['orders']} orders, {cfg['vehicles']} vehicles)...")
        seed_data(conn, scenario_name, cfg["orders"], cfg["vehicles"])

    conn.close()

    print("=" * 60)
    print("  🎉 Seed hoàn tất! Chạy benchmark ngay:")
    print("     k6 run --env TARGET=fastapi  --env SCENARIO=<name> benchmark/k6_routing.js")
    print("     k6 run --env TARGET=quarkus  --env SCENARIO=<name> benchmark/k6_routing.js")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    main()
