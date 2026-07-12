from sqlalchemy.orm import Session

from app.repositories.region_restriction_repository import (
    RegionRestrictionRepository,
)
from app.schemas.region_restriction import (
    RegionRestrictionCreate,
    RegionRestrictionUpdate,
)


class RestrictionService:

    def __init__(self):
        self.repository = RegionRestrictionRepository()

    def get_all(self, db: Session):
        return self.repository.get_all(db)

    def get_by_id(self, db: Session, restriction_id: int):
        return self.repository.get_by_id(db, restriction_id)

    def create(self, db: Session, restriction: RegionRestrictionCreate):
        return self.repository.create(db, restriction)

    def update(
        self,
        db: Session,
        restriction_id: int,
        restriction: RegionRestrictionUpdate,
    ):
        return self.repository.update(db, restriction_id, restriction)

    def delete(self, db: Session, restriction_id: int):
        return self.repository.delete(db, restriction_id)

    def get_by_vehicle(self, db: Session, vehicle_type: str):
        return self.repository.get_by_vehicle(db, vehicle_type)