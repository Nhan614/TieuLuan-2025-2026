from sqlalchemy import Column, Integer, String, ForeignKey
from sqlalchemy.orm import relationship

from app.database.session import Base


class Vehicle(Base):
    __tablename__ = "vehicles"

    id = Column(Integer, primary_key=True, index=True)

    code = Column(String(20), unique=True, nullable=False)

    name = Column(String(100), nullable=False)

    type = Column(String(20), nullable=False)

    capacity = Column(Integer, nullable=False)

    gross_weight = Column(Integer, nullable=False)

    max_distance = Column(Integer, default=200)

    speed = Column(Integer, default=40)

    working_start = Column(Integer, default=480)

    working_end = Column(Integer, default=1080)

    depot_id = Column(Integer, ForeignKey("depots.id"))

    is_active = Column(Integer, default=1)

    depot = relationship("Depot", back_populates="vehicles")

    routes = relationship("Route", back_populates="vehicle")