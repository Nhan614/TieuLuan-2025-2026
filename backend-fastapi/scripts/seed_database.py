import json
import random
import sys
import os
import argparse

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from app.models.route import Route
from app.models.route_detail import RouteDetail

# Allow running from project root: python scripts/seed_database.py

from faker import Faker
from sqlalchemy.orm import Session

from app.database.session import SessionLocal
from app.database.init_db import init_db
from app.models.depot import Depot
from app.models.vehicle import Vehicle
from app.models.order import Order
from app.models.region_restriction import RegionRestriction
from app.models.enums import VehicleType, OrderStatus

fake = Faker("vi_VN")

SEED = 2026

random.seed(SEED)
Faker.seed(SEED)
fake.seed_instance(SEED)

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

# ---------------------------------------------------------------------------
# Command Line Arguments
# ---------------------------------------------------------------------------

parser = argparse.ArgumentParser(
    description="Seed database for Last Mile Delivery Benchmark"
)

parser.add_argument(
    "--vehicles",
    type=int,
    default=10,
    help="Number of vehicles"
)

parser.add_argument(
    "--orders",
    type=int,
    default=200,
    help="Number of orders"
)

parser.add_argument(
    "--restrictions",
    type=int,
    default=10,
    help="Number of region restrictions"
)

parser.add_argument(
    "--reset",
    action="store_true",
    help="Delete all existing data before seeding"
)

args = parser.parse_args()

NUM_VEHICLES = args.vehicles
NUM_ORDERS = args.orders
NUM_RESTRICTIONS = args.restrictions

# Ho Chi Minh City bounding box
LAT_MIN, LAT_MAX = 10.65, 10.90
LON_MIN, LON_MAX = 106.55, 106.85

# Thời gian làm việc
WORKING_START = 480
WORKING_END = 1080

# Các cụm giao hàng mô phỏng
CLUSTERS = [
    {
        "name": "District 1",
        "center": (10.7769,106.7009),
        "weight":22,
        "sigma":0.004
    },
    {
        "name":"District 3",
        "center":(10.7868,106.6901),
        "weight":15,
        "sigma":0.006
    },
    {
        "name":"Binh Thanh",
        "center":(10.8106,106.7091),
        "weight":16,
        "sigma":0.008
    },
    {
        "name":"Go Vap",
        "center":(10.8387,106.6654),
        "weight":12,
        "sigma":0.010
    },
    {
        "name":"District 7",
        "center":(10.7298,106.7218),
        "weight":13,
        "sigma":0.009
    },
    {
        "name":"Thu Duc",
        "center":(10.8494,106.7718),
        "weight":9,
        "sigma":0.012
    },
    {
        "name":"Tan Binh",
        "center":(10.8015,106.6520),
        "weight":8,
        "sigma":0.009
    },
    {
        "name":"Binh Tan",
        "center":(10.7655,106.6118),
        "weight":5,
        "sigma":0.011
    },
]

# Ho Chi Minh City bounding box (rough)
LAT_MIN, LAT_MAX = 10.65, 10.90
LON_MIN, LON_MAX = 106.55, 106.85

# Time window boundaries (minutes from 00:00)
WORKING_START = 420   # 07:00 (Mở rộng ca làm việc)
WORKING_END = 1260    # 21:00 (Mở rộng ca làm việc)


# ---------------------------------------------------------------------------
# Helper functions  
# ---------------------------------------------------------------------------
def random_location():

    cluster = random.choices(
        CLUSTERS,
        weights=[c["weight"] for c in CLUSTERS],
        k=1
    )[0]

    lat = round(
        cluster["center"][0] + random.gauss(0, cluster["sigma"]),
        6
    )

    lon = round(
        cluster["center"][1] + random.gauss(0, cluster["sigma"]),
        6
    )

    return lat, lon

def random_time_window():
    """
    Sinh Time Window thực tế.
    """

    slots = [
        (420, 720),   # 07:00-12:00 (Ca Sáng)
        (780, 1080),  # 13:00-18:00 (Ca Chiều)
        (1080, 1260), # 18:00-21:00 (Ca Tối)
    ]

    weights = [45, 45, 10]

    begin, end = random.choices(
        slots,
        weights=weights,
        k=1
    )[0]

    # Nới lỏng: Time window kéo dài từ 3 đến 5 tiếng
    start = random.randint(begin, end - 180)
    finish = start + random.randint(180, 300)

    finish = min(finish, end)

    return start, finish


def make_geojson_circle(lat: float, lon: float, radius_km: float) -> str:
    """Return a minimal GeoJSON Point + radius as a JSON string (placeholder geometry)."""
    return json.dumps({
        "type": "Feature",
        "geometry": {
            "type": "Point",
            "coordinates": [lon, lat],
        },
        "properties": {
            "radius_km": radius_km,
        },
    })


# ---------------------------------------------------------------------------
# Seeding functions
# ---------------------------------------------------------------------------
def reset_database(db: Session):

    print("🗑 Resetting database...")

    db.query(RouteDetail).delete()

    db.query(Route).delete()

    db.query(Order).delete()

    db.query(Vehicle).delete()

    db.query(RegionRestriction).delete()

    db.query(Depot).delete()

    db.commit()

    print("✓ Database reset completed")

def seed_depot(db: Session) -> Depot:
    depot = Depot(
        code="DEPOT-HCM-01",
        name="Kho Tổng Hồ Chí Minh",
        address="123 Nguyễn Văn Linh, Quận 7, TP. Hồ Chí Minh",
        latitude=10.7308,
        longitude=106.6985,
        working_start=WORKING_START,
        working_end=WORKING_END,
        is_active=1,
    )
    db.add(depot)
    db.flush()  # get id without committing
    print(f"  ✓ Depot created: {depot.code} (id={depot.id})")
    return depot


def seed_vehicles(db: Session, depot_id: int) -> list[Vehicle]:

    vehicles = []

    # Phân bố phương tiện thực tế
    vehicle_distribution = (
        [VehicleType.MOTORBIKE] * 7 +
        [VehicleType.VAN] * 2 +
        [VehicleType.TRUCK]
    )

    for i in range(NUM_VEHICLES):

        # Nếu số xe lớn hơn cấu hình thì mặc định thêm Motorbike
        if i < len(vehicle_distribution):
            vtype = vehicle_distribution[i]
        else:
            vtype = VehicleType.MOTORBIKE

        if vtype == VehicleType.MOTORBIKE:
            capacity = 60              # kg
            gross_weight = 200         # kg
            speed = 35                 # km/h
            max_dist = 120             # km
            length = 2.0
            width = 0.8
            height = 1.2

        elif vtype == VehicleType.VAN:
            capacity = 400             # kg
            gross_weight = 3500        # kg
            speed = 45                 # km/h
            max_dist = 250             # km
            length = 5.5
            width = 2.0
            height = 2.1

        else:  # TRUCK
            capacity = 1500            # kg
            gross_weight = 10000       # kg
            speed = 35                 # km/h
            max_dist = 300             # km
            length = 8.0
            width = 2.5
            height = 3.0

        vehicle = Vehicle(
            code=f"VEH-{i+1:03d}",
            name=f"Xe {vtype.value.capitalize()} #{i+1:03d}",
            vehicle_type=vtype,
            capacity=capacity,
            gross_weight=gross_weight,
            length=length,
            width=width,
            height=height,
            average_speed=speed,
            max_distance=max_dist,
            working_start=WORKING_START,
            working_end=WORKING_END,
            depot_id=depot_id,
            is_active=1,
        )

        db.add(vehicle)
        vehicles.append(vehicle)

    db.flush()

    motorbike = sum(v.vehicle_type == VehicleType.MOTORBIKE for v in vehicles)
    van = sum(v.vehicle_type == VehicleType.VAN for v in vehicles)
    truck = sum(v.vehicle_type == VehicleType.TRUCK for v in vehicles)

    print(
        f"  ✓ {len(vehicles)} Vehicles created "
        f"(Motorbike={motorbike}, Van={van}, Truck={truck})"
    )

    return vehicles

def seed_orders(db: Session) -> list[Order]:
    orders = []

    for i in range(1, NUM_ORDERS + 1):
        tw_start, tw_end = random_time_window()
        lat, lon = random_location()
        order = Order(
            code=f"ORD-{i:05d}",
            customer_name=fake.name(),
            customer_phone=fake.phone_number(),
            address=fake.address(),
            latitude=lat,
            longitude=lon,
            osm_node_id=None,
            demand=random.choices([1,2,3,5,8], weights=[35,30,20,10,5])[0],
            service_time=random.choices([5, 10, 15], weights=[60, 30, 10], k=1)[0],
            time_window_start=tw_start,
            time_window_end=tw_end,
            priority=1,
            status=OrderStatus.PENDING,
            note=None,
        )
        db.add(order)
        orders.append(order)

    db.flush()
    print(f"  ✓ {len(orders)} Orders created")
    return orders


def seed_region_restrictions(db: Session) -> list[RegionRestriction]:
    restrictions = []
    vehicle_types = list(VehicleType)

    for i in range(1, NUM_RESTRICTIONS + 1):
        lat, lon = random_location()
        radius_km = round(random.uniform(0.5, 5.0), 2)
        vtype = vehicle_types[i % len(vehicle_types)]

        # Restriction window during rush hours
        start_time = random.choice([420, 480, 630])   # 07:00, 08:00, 10:30
        end_time = start_time + random.randint(60, 180)

        restriction = RegionRestriction(
            code=f"RES-{i:03d}",
            name=f"Khu vực hạn chế #{i:03d}",
            vehicle_type=vtype,
            max_gross_weight=random.choice([1500, 3500, 5000, 10000]),
            start_time=start_time,
            end_time=end_time,
            geometry=make_geojson_circle(lat, lon, radius_km),
            description=f"Hạn chế xe {vtype.value} trong giờ cao điểm",
        )
        db.add(restriction)
        restrictions.append(restriction)

    db.flush()
    print(f"  ✓ {len(restrictions)} Region Restrictions created")
    return restrictions


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def seed():

    print("\n🌱 Seeding Last Mile Delivery Database...\n")

    init_db()

    db: Session = SessionLocal()

    try:

        if args.reset:
            reset_database(db)

        depot = seed_depot(db)

        seed_vehicles(db, depot.id)

        seed_orders(db)

        seed_region_restrictions(db)

        db.commit()

        print("\n===================================")
        print(" Seed completed successfully")
        print("===================================")
        print(f"Depot          : 1")
        print(f"Vehicles       : {NUM_VEHICLES}")
        print(f"Orders         : {NUM_ORDERS}")
        print(f"Restrictions   : {NUM_RESTRICTIONS}")
        print("===================================\n")

    except Exception as exc:

        db.rollback()

        print(f"\n❌ Seed failed: {exc}")

        raise

    finally:

        db.close()

if __name__ == "__main__":
    seed()
