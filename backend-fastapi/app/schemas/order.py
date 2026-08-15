from typing import Optional

from pydantic import BaseModel, ConfigDict

from app.models.enums import OrderStatus


class OrderBase(BaseModel):
    code: str

    customer_name: str
    customer_phone: Optional[str] = None

    address: str

    latitude: float
    longitude: float

    osm_node_id: Optional[str] = None

    demand: int
    volume: Optional[float] = None

    service_time: int = 5

    time_window_start: int
    time_window_end: int

    priority: int = 1

    status: OrderStatus = OrderStatus.PENDING

    note: Optional[str] = None


class OrderCreate(OrderBase):
    pass


class OrderUpdate(BaseModel):
    customer_name: Optional[str] = None
    customer_phone: Optional[str] = None
    address: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    osm_node_id: Optional[str] = None
    demand: Optional[int] = None
    volume: Optional[float] = None
    service_time: Optional[int] = None
    time_window_start: Optional[int] = None
    time_window_end: Optional[int] = None
    priority: Optional[int] = None
    status: Optional[OrderStatus] = None
    note: Optional[str] = None


class OrderResponse(OrderBase):
    id: int

    model_config = ConfigDict(from_attributes=True)