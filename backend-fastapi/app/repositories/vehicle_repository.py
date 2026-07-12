from app.models.vehicle import Vehicle
from app.repositories.base_repository import BaseRepository


class VehicleRepository(BaseRepository[Vehicle]):

    def __init__(self):
        super().__init__(Vehicle)

    def get_available_vehicles(self, db):
        return (
            db.query(Vehicle)
            .filter(Vehicle.is_active == 1)
            .all()
        )