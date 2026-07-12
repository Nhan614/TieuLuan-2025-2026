from sqlalchemy import Column, Integer, String, Enum

from app.database.session import Base
from app.models.enums import VehicleType


class RegionRestriction(Base):
    __tablename__ = "region_restrictions"

    id = Column(Integer, primary_key=True, index=True)

    code = Column(String(20), unique=True, nullable=False)

    name = Column(String(100), nullable=False)

    vehicle_type = Column(
        Enum(VehicleType),
        nullable=False
    )

    # Giới hạn tải trọng (kg)
    max_gross_weight = Column(Integer, nullable=False)

    # Khung giờ cấm (phút từ 00:00)
    start_time = Column(Integer, nullable=False)

    end_time = Column(Integer, nullable=False)

    # Vùng giới hạn (GeoJSON hoặc WKT)
    geometry = Column(String, nullable=False)

    description = Column(String(255))