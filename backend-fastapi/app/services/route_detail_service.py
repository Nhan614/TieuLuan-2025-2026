from sqlalchemy.orm import Session

from app.repositories.route_detail_repository import RouteDetailRepository
from app.schemas.route_detail import RouteDetailCreate, RouteDetailUpdate


class RouteDetailService:

    def __init__(self):
        self.repository = RouteDetailRepository()

    def get_all(self, db: Session):
        return self.repository.get_all(db)

    def get_by_id(self, db: Session, detail_id: int):
        return self.repository.get_by_id(db, detail_id)

    def create(self, db: Session, detail: RouteDetailCreate):
        return self.repository.create(db, detail)

    def update(self, db: Session, detail_id: int, detail: RouteDetailUpdate):
        return self.repository.update(db, detail_id, detail)

    def delete(self, db: Session, detail_id: int):
        return self.repository.delete(db, detail_id)
