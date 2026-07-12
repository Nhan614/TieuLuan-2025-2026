from sqlalchemy import Column, Integer, Float, ForeignKey
from sqlalchemy.orm import relationship

from app.database.session import Base


class RouteDetail(Base):
    __tablename__ = "route_details"

    id = Column(Integer, primary_key=True, index=True)

    route_id = Column(
        Integer,
        ForeignKey("routes.id"),
        nullable=False
    )

    order_id = Column(
        Integer,
        ForeignKey("orders.id"),
        nullable=False
    )

    # Thứ tự giao hàng
    sequence = Column(Integer, nullable=False)

    arrival_time = Column(Integer)

    # Thời gian rời điểm giao
    departure_time = Column(Integer)

    # Khoảng cách từ điểm trước
    travel_distance = Column(Float, default=0)

    # Thời gian di chuyển từ điểm trước
    travel_time = Column(Integer, default=0)

    latitude = Column(Float, nullable=False)

    longitude = Column(Float, nullable=False)

    route = relationship(
        "Route",
        back_populates="route_details"
    )

    order = relationship(
        "Order",
        back_populates="route_details"
    )