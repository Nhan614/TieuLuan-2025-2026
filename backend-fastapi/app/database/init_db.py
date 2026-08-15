from app.database.session import Base, engine

# import all models so SQLAlchemy registers them before create_all()
from app.models.depot import Depot
from app.models.vehicle import Vehicle
from app.models.order import Order
from app.models.region_restriction import RegionRestriction


def init_db():
    Base.metadata.create_all(bind=engine)