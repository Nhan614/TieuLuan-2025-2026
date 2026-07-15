import math
import random
import time
from sqlalchemy.orm import Session

from app.services.depot_service import DepotService
from app.services.order_service import OrderService
from app.services.vehicle_service import VehicleService
from app.services.osrm_service import OSRMService
from app.services.restriction_service import RestrictionService

from app.solver.routing_solver import RoutingSolver


class RoutingService:

    def __init__(self):
        self.depot_service = DepotService()
        self.vehicle_service = VehicleService()
        self.order_service = OrderService()
        self.restriction_service = RestrictionService()

    @staticmethod
    def _kmeans_clustering(points: list, k: int, max_iters: int = 20) -> list:
        """
        Thuật toán K-Means thuần giúp phân cụm đơn hàng theo vùng địa lý.
        points: list các dict {"lat": float, "lon": float, "order_obj": Order}
        """
        if not points or k <= 0:
            return []
        if len(points) <= k:
            return [[p] for p in points]

        # Khởi tạo ngẫu nhiên k tâm cụm
        random.seed(42)
        centroids = random.sample(points, k)
        centroids_coords = [[c["lat"], c["lon"]] for c in centroids]
        clusters = [[] for _ in range(k)]

        for _ in range(max_iters):
            clusters = [[] for _ in range(k)]
            
            # Gán đơn hàng vào tâm cụm gần nhất
            for p in points:
                min_dist = float('inf')
                best_idx = 0
                for i, (c_lat, c_lon) in enumerate(centroids_coords):
                    dist = ((p["lat"] - c_lat) ** 2 + (p["lon"] - c_lon) ** 2)
                    if dist < min_dist:
                        min_dist = dist
                        best_idx = i
                clusters[best_idx].append(p)

            # Cập nhật tâm cụm mới
            new_centroids_coords = []
            for i in range(k):
                cluster_points = clusters[i]
                if not cluster_points:
                    new_centroids_coords.append(centroids_coords[i])
                    continue
                avg_lat = sum(p["lat"] for p in cluster_points) / len(cluster_points)
                avg_lon = sum(p["lon"] for p in cluster_points) / len(cluster_points)
                new_centroids_coords.append([avg_lat, avg_lon])

            if new_centroids_coords == centroids_coords:
                break
            centroids_coords = new_centroids_coords

        return clusters

    def optimize(self, db: Session):

        start_time = time.perf_counter()

        # -------------------------------------------------
        # 1. Load data
        # -------------------------------------------------
        depot = self.depot_service.get_default_depot(db)
        vehicles = self.vehicle_service.get_available_vehicles(db)
        orders = self.order_service.get_pending_orders(db)   
        db_restrictions = self.restriction_service.get_all(db)

        if depot is None:
            raise ValueError("Depot not found")
        if not vehicles:
            raise ValueError("No available vehicles")
        if not orders:
            raise ValueError("No pending orders")

        num_vehicles = len(vehicles)

        # -------------------------------------------------
        # 2. Thực hiện Phân cụm Đơn hàng
        # -------------------------------------------------
        points_to_cluster = [
            {"lat": o.latitude, "lon": o.longitude, "order_obj": o}
            for o in orders
        ]
        clustered_data = self._kmeans_clustering(points_to_cluster, k=num_vehicles)

        optimized_routes = []

        # -------------------------------------------------
        # 3. Chạy tối ưu hóa độc lập cho từng Xe trên từng Cụm
        # -------------------------------------------------
        for vehicle_idx, vehicle in enumerate(vehicles):
            cluster = clustered_data[vehicle_idx] if vehicle_idx < len(clustered_data) else []
            if not cluster:
                # Xe không được phân phối đơn hàng nào
                optimized_routes.append({
                    "vehicle_id": vehicle.id,
                    "vehicle_code": vehicle.code,
                    "route": [0, 0],
                    "orders": [],
                })
                continue

            cluster_orders = [c["order_obj"] for c in cluster]

            # Build tọa độ riêng cho cụm này (Depot luôn ở index 0)
            coordinates = [(depot.latitude, depot.longitude)]
            for o in cluster_orders:
                coordinates.append((o.latitude, o.longitude))

            matrix = OSRMService.get_distance_matrix(coordinates)
            distance_matrix = matrix["distances"]

            vehicles_data = [
                {
                    "id": vehicle.id,
                    "code": vehicle.code,
                    "capacity": 9999999,
                    "gross_weight": vehicle.gross_weight or 2000,
                    "average_speed": vehicle.average_speed or 40,
                    "working_start": vehicle.working_start or 480,
                    "working_end": vehicle.working_end or 1080
                }
            ]

            orders_data = [
                {
                    "id": o.id,
                    "code": o.code,
                    "latitude": o.latitude,
                    "longitude": o.longitude,
                    "demand": o.demand if o.demand is not None else 1, # Tránh rỗng
                    "window_start": o.time_window_start if o.time_window_start is not None else 0,
                    "window_end": o.time_window_end if o.time_window_end is not None else 1440
                }
                for o in cluster_orders
            ]

            # Giải quyết bài toán định tuyến cho cụm hiện tại
            solver_results = RoutingSolver.solve(
                distance_matrix=distance_matrix,
                vehicles_data=vehicles_data,
                orders_data=orders_data,
                db_restrictions=db_restrictions,
                depot=0,
                time_limit=2,
            )

            vehicle_orders = []
            actual_route = [0, 0]
            route_distance = 0

            if solver_results and len(solver_results) > 0:
                # Vì mỗi cụm chúng ta chỉ truyền 1 xe vào giải, kết quả sẽ nằm ở phần tử đầu tiên
                best_route_data = solver_results[0]
                node_list = best_route_data["route"]       # Đây mới là mảng [0, 1, 3, 0]
                route_distance = best_route_data["distance"] # Quãng đường di chuyển (mét hoặc giây)

                for index in node_list:
                    if index == 0:
                        continue
                    
                    # Chống tràn chỉ mục cụm an toàn
                    if index - 1 < len(cluster_orders):
                        vehicle_orders.append({
                            "order_id": cluster_orders[index - 1].id,
                            "order_code": cluster_orders[index - 1].code,
                        })
                actual_route = node_list
            else:
                actual_route = [0, 0]

            optimized_routes.append({
                "vehicle_id": vehicle.id,
                "vehicle_code": vehicle.code,
                "route": actual_route,
                "distance": route_distance, 
                "orders": vehicle_orders,
            })

        # -------------------------------------------------
        # Trả về kết quả sau tối ưu
        # -------------------------------------------------
        elapsed_ms = round(
            (time.perf_counter() - start_time) * 1000,
            2,
        )           
        return {
            "benchmark": {
                "framework": "FastAPI",
                "algorithm": "Google OR-Tools",
                "clustering": "K-Means",
                "execution_time_ms": elapsed_ms,
                "osrm_requests": len(clustered_data),
                "solver_runs": len(clustered_data),
            },
            "summary": {
                "depot": depot.code,
                "vehicle_count": len(vehicles),
                "order_count": len(orders),
                "cluster_count": len(clustered_data),
                "solver_runs": len(clustered_data),
            },
            "routes": optimized_routes,
        }