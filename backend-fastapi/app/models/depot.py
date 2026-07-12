from sqlalchemy import Column, Integer, String, Float
from sqlalchemy.orm import relationship

from app.database.session import Base


class Depot(Base):
    __tablename__ = "depots"

    id = Column(Integer, primary_key=True, index=True)

    # Mã kho
    code = Column(String(20), unique=True, nullable=False)

    name = Column(String(100), nullable=False)

    address = Column(String(255), nullable=False)

    # Tọa độ
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)

    # Thời gian hoạt động (phút từ 00:00)
    working_start = Column(Integer, default=480)     # 08:00
    working_end = Column(Integer, default=1080)      # 18:00

    is_active = Column(Integer, default=1, nullable=False)

    vehicles = relationship(
        "Vehicle",
        back_populates="depot"
    )