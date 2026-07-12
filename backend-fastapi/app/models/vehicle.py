from sqlalchemy import Column, Integer, String, ForeignKey, Float
from sqlalchemy.orm import relationship

from sqlalchemy import Enum

from app.models.enums import VehicleType
from app.database.session import Base


class Vehicle(Base):
    __tablename__ = "vehicles"

    id = Column(Integer, primary_key=True, index=True)

    code = Column(String(20), unique=True, nullable=False)

    name = Column(String(100), nullable=False)

    vehicle_type = Column(
    Enum(VehicleType),
    nullable=False
)

    capacity = Column(Integer, nullable=False)

    gross_weight = Column(Integer, nullable=False)

    length = Column(Float, nullable=True)
    width = Column(Float, nullable=True)
    height = Column(Float, nullable=True)

    average_speed = Column(Integer, default=40)

    max_distance = Column(Integer, default=200)

    working_start = Column(Integer, default=480)   # 08:00
    working_end = Column(Integer, default=1080)    # 18:00

    depot_id = Column(Integer, ForeignKey("depots.id"), nullable=False)

    is_active = Column(Integer, default=1)

    depot = relationship("Depot", back_populates="vehicles")

    routes = relationship(
        "Route",
        back_populates="vehicle",
        cascade="all, delete-orphan"
    )