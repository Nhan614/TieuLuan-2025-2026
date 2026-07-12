from sqlalchemy import Column, Integer, String, Float

from app.database.session import Base


class RegionRestriction(Base):
    __tablename__ = "region_restrictions"

    id = Column(Integer, primary_key=True, index=True)

    code = Column(String(20), unique=True)

    name = Column(String(100), nullable=False)

    vehicle_type = Column(String(20), nullable=False)

    max_gross_weight = Column(Integer, nullable=False)

    start_time = Column(Integer, nullable=False)

    end_time = Column(Integer, nullable=False)

    latitude = Column(Float, nullable=False)

    longitude = Column(Float, nullable=False)

    radius = Column(Integer, nullable=False)

    description = Column(String(255))