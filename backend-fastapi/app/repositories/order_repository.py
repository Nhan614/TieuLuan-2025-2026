from app.models.order import Order
from app.repositories.base_repository import BaseRepository


class OrderRepository(BaseRepository[Order]):

    def __init__(self):
        super().__init__(Order)

    def get_pending_orders(self, db):
        return (
            db.query(Order)
            .filter(Order.status == "PENDING")
            .all()
        )