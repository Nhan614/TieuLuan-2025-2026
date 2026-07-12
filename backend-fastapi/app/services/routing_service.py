from sqlalchemy.orm import Session

from app.services.vehicle_service import VehicleService
from app.services.order_service import OrderService
from app.services.restriction_service import RestrictionService


class RoutingService:

    def __init__(self):
        self.vehicle_service = VehicleService()
        self.order_service = OrderService()
        self.restriction_service = RestrictionService()

    def optimize(self, db: Session):

        vehicles = self.vehicle_service.get_available_vehicles(db)

        orders = self.order_service.get_pending_orders(db)

        # TODO:
        # Build Time Matrix
        # Build Distance Matrix
        # Apply Time Window
        # Apply Capacity
        # Apply Region Restriction
        # Solve with Google OR-Tools

        return {
            "vehicles": vehicles,
            "orders": orders
        }