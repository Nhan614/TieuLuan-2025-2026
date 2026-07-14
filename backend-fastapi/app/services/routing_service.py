from sqlalchemy.orm import Session

from app.services.depot_service import DepotService
from app.services.order_service import OrderService
from app.services.vehicle_service import VehicleService
from app.services.osrm_service import OSRMService

from app.solver.routing_solver import RoutingSolver


class RoutingService:

    def __init__(self):
        self.depot_service = DepotService()
        self.vehicle_service = VehicleService()
        self.order_service = OrderService()

    def optimize(self, db: Session):

        # -------------------------------------------------
        # Load data
        # -------------------------------------------------

        depot = self.depot_service.get_default_depot(db)
        vehicles = self.vehicle_service.get_available_vehicles(db)
        orders = self.order_service.get_pending_orders(db)

        if depot is None:
            raise ValueError("Depot not found")

        if not vehicles:
            raise ValueError("No available vehicles")

        if not orders:
            raise ValueError("No pending orders")

        # -------------------------------------------------
        # Build Coordinates
        # Depot luôn là node đầu tiên
        # -------------------------------------------------

        coordinates = [
            (
                depot.latitude,
                depot.longitude,
            )
        ]

        for order in orders:
            coordinates.append(
                (
                    order.latitude,
                    order.longitude,
                )
            )

        # -------------------------------------------------
        # Get Distance Matrix từ OSRM
        # -------------------------------------------------

        matrix = OSRMService.get_distance_matrix(
            coordinates
        )

        distance_matrix = matrix["distances"]

        # Chưa dùng, để dành cho Time Window
        duration_matrix = matrix["durations"]

        # -------------------------------------------------
        # Solve bằng Google OR-Tools
        # -------------------------------------------------

        routes = RoutingSolver.solve(
            distance_matrix=distance_matrix,
            num_vehicles=len(vehicles),
            time_limit=1,
        )

        if routes is None:
            raise ValueError("No feasible solution found")

        # -------------------------------------------------
        # Convert Route -> Order
        # -------------------------------------------------

        optimized_routes = []

        for vehicle, route in zip(vehicles, routes):

            vehicle_orders = []

            for index in route:

                # Depot
                if index == 0:
                    continue

                vehicle_orders.append(
                    {
                        "order_id": orders[index - 1].id,
                        "order_code": orders[index - 1].code,
                    }
                )

            optimized_routes.append(
                {
                    "vehicle_id": vehicle.id,
                    "vehicle_code": vehicle.code,
                    "route": route,
                    "orders": vehicle_orders,
                }
            )

        # -------------------------------------------------
        # TODO
        # Save Route
        # Save Route Detail
        # Update Order Status
        # Apply Capacity
        # Apply Time Window
        # Apply Region Restriction
        # -------------------------------------------------

        return {
            "depot": {
                "id": depot.id,
                "code": depot.code,
            },
            "vehicle_count": len(vehicles),
            "order_count": len(orders),
            "routes": optimized_routes,
            "distance_matrix": distance_matrix,
            "duration_matrix": duration_matrix,
        }