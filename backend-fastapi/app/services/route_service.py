from sqlalchemy.orm import Session

from app.repositories.route_repository import RouteRepository
from app.schemas.route import RouteCreate


class RouteService:

    def __init__(self):
        self.repository = RouteRepository()

    def get_all(self, db: Session):
        return self.repository.get_all(db)

    def get_by_id(self, db: Session, route_id: int):
        return self.repository.get_by_id(db, route_id)

    def create(self, db: Session, route: RouteCreate):
        return self.repository.create(db, route)