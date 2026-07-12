from app.database.session import Base, engine

# import all models so SQLAlchemy registers them before create_all()
from app.models.depot import Depot
from app.models.vehicle import Vehicle
from app.models.order import Order
from app.models.route import Route
from app.models.route_detail import RouteDetail
from app.models.region_restriction import RegionRestriction
from app.models.benchmark_result import BenchmarkResult


def init_db():
    Base.metadata.create_all(bind=engine)