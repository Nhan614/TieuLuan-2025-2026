from sqlalchemy import (
    Column,
    Integer,
    Float,
    Date,
    ForeignKey,
    Enum,
)
from sqlalchemy.orm import relationship

from app.database.session import Base
from app.models.enums import RouteStatus, SolverName


class Route(Base):
    __tablename__ = "routes"

    id = Column(Integer, primary_key=True, index=True)

    # Xe thực hiện tuyến
    vehicle_id = Column(
        Integer,
        ForeignKey("vehicles.id"),
        nullable=False
    )

    # Ngày chạy tuyến
    route_date = Column(Date, nullable=False)

    # Bộ giải sử dụng
    solver_name = Column(
        Enum(SolverName),
        default=SolverName.ORTOOLS,
        nullable=False
    )

    # Giá trị hàm mục tiêu của OR-Tools
    objective_value = Column(Float, default=0)

    # Tổng quãng đường (km)
    total_distance = Column(Float, default=0)

    # Tổng thời gian (phút)
    total_duration = Column(Integer, default=0)

    # Số đơn giao
    total_orders = Column(Integer, default=0)

    # Thời gian solver chạy (giây)
    solver_time = Column(Float, default=0)

    # Trạng thái tuyến
    status = Column(
        Enum(RouteStatus),
        default=RouteStatus.PLANNED,
        nullable=False
    )

    vehicle = relationship(
        "Vehicle",
        back_populates="routes"
    )

    route_details = relationship(
        "RouteDetail",
        back_populates="route",
        cascade="all, delete-orphan"
    )