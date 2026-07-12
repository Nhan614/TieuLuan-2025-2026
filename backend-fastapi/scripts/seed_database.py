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
    default=500,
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

# Ho Chi Minh City bounding box (rough)
LAT_MIN, LAT_MAX = 10.65, 10.90
LON_MIN, LON_MAX = 106.55, 106.85

# Time window boundaries (minutes from 00:00)
WORKING_START = 480   # 08:00
WORKING_END = 1080    # 18:00


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def random_lat() -> float:
    return round(random.uniform(LAT_MIN, LAT_MAX), 6)


def random_lon() -> float:
    return round(random.uniform(LON_MIN, LON_MAX), 6)


def random_time_window():
    """Return (start, end) in minutes, at least 60 min apart."""
    start = random.randint(WORKING_START, WORKING_END - 120)
    end = start + random.randint(60, 180)
    end = min(end, WORKING_END)
    return start, end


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
    vehicle_types = list(VehicleType)
    vehicles = []

    for i in range(1, NUM_VEHICLES + 1):
        vtype = vehicle_types[i % len(vehicle_types)]

        if vtype == VehicleType.MOTORBIKE:
            capacity, gross_weight, speed, max_dist = 50, 150, 40, 100
            length, width, height = 2.0, 0.8, 1.2
        elif vtype == VehicleType.VAN:
            capacity, gross_weight, speed, max_dist = 500, 3500, 60, 300
            length, width, height = 5.5, 2.0, 2.1
        else:  # TRUCK
            capacity, gross_weight, speed, max_dist = 2000, 10000, 50, 500
            length, width, height = 8.0, 2.5, 3.0

        vehicle = Vehicle(
            code=f"VEH-{i:03d}",
            name=f"Xe {vtype.value.capitalize()} #{i:03d}",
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
    print(f"  ✓ {len(vehicles)} Vehicles created")
    return vehicles


def seed_orders(db: Session) -> list[Order]:
    orders = []

    for i in range(1, NUM_ORDERS + 1):
        tw_start, tw_end = random_time_window()

        order = Order(
            code=f"ORD-{i:05d}",
            customer_name=fake.name(),
            customer_phone=fake.phone_number(),
            address=fake.address(),
            latitude=random_lat(),
            longitude=random_lon(),
            osm_node_id=None,
            demand=random.randint(1, 200),
            service_time=random.choice([5, 10, 15]),
            time_window_start=tw_start,
            time_window_end=tw_end,
            priority=random.randint(1, 3),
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
        lat = random_lat()
        lon = random_lon()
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
