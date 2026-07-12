from sqlalchemy.orm import Session

from app.repositories.vehicle_repository import VehicleRepository
from app.schemas.vehicle import VehicleCreate, VehicleUpdate


class VehicleService:

    def __init__(self):
        self.repository = VehicleRepository()

    def get_all(self, db: Session):
        return self.repository.get_all(db)

    def get_by_id(self, db: Session, vehicle_id: int):
        return self.repository.get_by_id(db, vehicle_id)

    def create(self, db: Session, vehicle: VehicleCreate):
        return self.repository.create(db, vehicle)

    def update(self, db: Session, vehicle_id: int, vehicle: VehicleUpdate):
        return self.repository.update(db, vehicle_id, vehicle)

    def delete(self, db: Session, vehicle_id: int):
        return self.repository.delete(db, vehicle_id)

    def get_available_vehicles(self, db: Session):
        return self.repository.get_available_vehicles(db)