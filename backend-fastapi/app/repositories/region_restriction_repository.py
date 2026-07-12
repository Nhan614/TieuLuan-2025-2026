from app.models.region_restriction import RegionRestriction
from app.repositories.base_repository import BaseRepository


class RegionRestrictionRepository(BaseRepository[RegionRestriction]):

    def __init__(self):
        super().__init__(RegionRestriction)

    def get_by_vehicle(self, db, vehicle_type):
        return (
            db.query(RegionRestriction)
            .filter(
                RegionRestriction.vehicle_type == vehicle_type
            )
            .all()
        )