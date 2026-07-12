from sqlalchemy import Column, Integer, Float, String, Date, ForeignKey
from sqlalchemy.orm import relationship

from app.database.session import Base


class Route(Base):
    __tablename__ = "routes"

    id = Column(Integer, primary_key=True, index=True)

    vehicle_id = Column(Integer, ForeignKey("vehicles.id"))

    route_date = Column(Date)

    total_distance = Column(Float, default=0)

    total_duration = Column(Integer, default=0)

    total_orders = Column(Integer, default=0)

    solver_time = Column(Float, default=0)

    status = Column(String(20), default="PLANNED")

    vehicle = relationship("Vehicle", back_populates="routes")

    route_details = relationship(
        "RouteDetail",
        back_populates="route",
        cascade="all, delete-orphan",
    )