from sqlalchemy import Column, Integer, Float, ForeignKey
from sqlalchemy.orm import relationship

from app.database.session import Base


class RouteDetail(Base):
    __tablename__ = "route_details"

    id = Column(Integer, primary_key=True, index=True)

    route_id = Column(Integer, ForeignKey("routes.id"))

    order_id = Column(Integer, ForeignKey("orders.id"))

    sequence = Column(Integer, nullable=False)

    arrival_time = Column(Integer)

    departure_time = Column(Integer)

    travel_distance = Column(Float, default=0)

    travel_time = Column(Integer, default=0)

    route = relationship("Route", back_populates="route_details")

    order = relationship("Order", back_populates="route_details")