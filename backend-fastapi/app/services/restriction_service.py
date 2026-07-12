from sqlalchemy.orm import Session

from app.repositories.region_restriction_repository import (
    RegionRestrictionRepository,
)


class RestrictionService:

    def __init__(self):
        self.repository = RegionRestrictionRepository()

    def get_all(self, db: Session):
        return self.repository.get_all(db)

    def get_by_vehicle(self, db: Session, vehicle_type: str):
        return self.repository.get_by_vehicle(db, vehicle_type)