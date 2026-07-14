from sqlalchemy.orm import Session

from app.repositories.depot_repository import DepotRepository
from app.schemas.depot import DepotCreate, DepotUpdate


class DepotService:

    def __init__(self):
        self.repository = DepotRepository()

    def get_all(self, db: Session):
        return self.repository.get_all(db)

    def get_by_id(self, db: Session, depot_id: int):
        return self.repository.get_by_id(db, depot_id)

    def create(self, db: Session, depot: DepotCreate):
        return self.repository.create(db, depot)

    def update(self, db: Session, depot_id: int, depot: DepotUpdate):
        return self.repository.update(db, depot_id, depot)

    def delete(self, db: Session, depot_id: int):
        return self.repository.delete(db, depot_id)

    def get_default_depot(self, db: Session):
        depots = self.repository.get_all(db)

        if not depots:
            return None

        return depots[0]