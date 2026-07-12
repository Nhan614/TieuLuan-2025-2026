from sqlalchemy import Column, Integer, String, Float
from sqlalchemy.orm import relationship

from app.database.session import Base

from sqlalchemy import Enum

from app.models.enums import OrderStatus


class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)

    code = Column(String(20), unique=True, nullable=False)

    customer_name = Column(String(100), nullable=False)
    customer_phone = Column(String(20), nullable=True)

    address = Column(String(255), nullable=False)

    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)

    osm_node_id = Column(String(50), nullable=True)

    demand = Column(Integer, nullable=False)

    service_time = Column(Integer, default=5)

    time_window_start = Column(Integer, nullable=False)
    time_window_end = Column(Integer, nullable=False)

    priority = Column(Integer, default=1)

    status = Column(
    Enum(OrderStatus),
    default=OrderStatus.PENDING,
    nullable=False
)
    note = Column(String(255), nullable=True)

    route_details = relationship(
        "RouteDetail",
        back_populates="order"
    )