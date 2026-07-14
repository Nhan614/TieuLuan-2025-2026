from sqlalchemy.orm import Session

from app.repositories.order_repository import OrderRepository
from app.schemas.order import OrderCreate, OrderUpdate


class OrderService:

    def __init__(self):
        self.repository = OrderRepository()

    def get_all(self, db: Session):
        return self.repository.get_all(db)

    def get_by_id(self, db: Session, order_id: int):
        return self.repository.get_by_id(db, order_id)

    def create(self, db: Session, order: OrderCreate):
        return self.repository.create(db, order)

    def update(self, db: Session, order_id: int, order: OrderUpdate):
        return self.repository.update(db, order_id, order)

    def delete(self, db: Session, order_id: int):
        return self.repository.delete(db, order_id)

    def get_pending_orders(self, db: Session):
        return self.repository.get_pending_orders(db)
    
    def get_default_depot(self, db: Session):
        depots = self.repository.get_all(db)

        if not depots:
            return None

        return depots[0]