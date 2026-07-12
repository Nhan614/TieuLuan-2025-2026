from sqlalchemy import Column, Integer, String, Float
from app.database.session import Base


class TrafficZone(Base):
    __tablename__ = "traffic_zones"

    id = Column(Integer, primary_key=True)

    code = Column(String(20), unique=True)
    name = Column(String(100))

    latitude = Column(Float)
    longitude = Column(Float)

    radius = Column(Integer)   # mét