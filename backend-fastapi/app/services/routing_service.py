import math
import random
import time
import logging
from typing import List, Dict, Any, Tuple
from sqlalchemy.orm import Session

from app.services.depot_service import DepotService
from app.services.order_service import OrderService
from app.services.vehicle_service import VehicleService
from app.services.osrm_service import OSRMService
from app.services.restriction_service import RestrictionService

from app.solver.routing_solver import RoutingSolver
from app.utils.restriction_utils import (
    arc_crosses_restriction,
    vehicle_matches_restriction,
    time_windows_overlap,
)

logger = logging.getLogger(__name__)


class RoutingService:

    def __init__(self):
        self.depot_service = DepotService()
        self.vehicle_service = VehicleService()
        self.order_service = OrderService()
        self.restriction_service = RestrictionService()

    @staticmethod
    def _kmeans_spatiotemporal_clustering(points: list, k: int, max_iters: int = 30) -> list:
        """
        Phân cụm K-Means Không Gian - Thời Gian chuẩn hóa (Min-Max Scaling).
        Đưa Lat, Lon và Time Window về cùng thang đo [0, 1] để K-Means không bị lệch trọng số.
        """
        if not points or k <= 0:
            return []
        if len(points) <= k:
            return [[p] for p in points]

        # 1. Trích xuất features thô
        lats = [p["lat"] for p in points]
        lons = [p["lon"] for p in points]
        tws = [(p["order_obj"].time_window_start or 450) for p in points]

        min_lat, max_lat = min(lats), max(lats)
        min_lon, max_lon = min(lons), max(lons)
        min_tw, max_tw = min(tws), max(tws)

        range_lat = (max_lat - min_lat) or 1.0
        range_lon = (max_lon - min_lon) or 1.0
        range_tw = (max_tw - min_tw) or 1.0

        # Trọng số ưu tiên (70% Không gian, 30% Khung giờ giao)
        W_GEO = 0.7
        W_TIME = 0.3

        def normalize(p) -> Tuple[float, float, float]:
            n_lat = (p["lat"] - min_lat) / range_lat * W_GEO
            n_lon = (p["lon"] - min_lon) / range_lon * W_GEO
            n_tw = ((p["order_obj"].time_window_start or 450) - min_tw) / range_tw * W_TIME
            return n_lat, n_lon, n_tw

        norm_features = [normalize(p) for p in points]

        random.seed(42)
        centroids_idx = random.sample(range(len(points)), k)
        centroids = [norm_features[idx] for idx in centroids_idx]

        clusters = [[] for _ in range(k)]

        # 2. Vòng lặp Clustering
        for iter_num in range(max_iters):
            clusters = [[] for _ in range(k)]

            # Assignment step
            for idx, feat in enumerate(norm_features):
                min_dist = float('inf')
                best_c = 0
                for c_idx, c_feat in enumerate(centroids):
                    dist = (feat[0] - c_feat[0])**2 + (feat[1] - c_feat[1])**2 + (feat[2] - c_feat[2])**2
                    if dist < min_dist:
                        min_dist = dist
                        best_c = c_idx
                clusters[best_c].append(points[idx])

            # Update centroids step
            new_centroids = []
            max_shift = 0.0

            for c_idx in range(k):
                c_points_idx = [i for i, p in enumerate(points) if p in clusters[c_idx]]
                if not c_points_idx:
                    new_centroids.append(centroids[c_idx])
                    continue

                avg_lat = sum(norm_features[i][0] for i in c_points_idx) / len(c_points_idx)
                avg_lon = sum(norm_features[i][1] for i in c_points_idx) / len(c_points_idx)
                avg_tw = sum(norm_features[i][2] for i in c_points_idx) / len(c_points_idx)
                
                new_c = (avg_lat, avg_lon, avg_tw)
                old_c = centroids[c_idx]

                shift = math.sqrt((new_c[0]-old_c[0])**2 + (new_c[1]-old_c[1])**2 + (new_c[2]-old_c[2])**2)
                if shift > max_shift:
                    max_shift = shift

                new_centroids.append(new_c)

            centroids = new_centroids

            # Ngưỡng hội tụ an toàn (Tolerance 1e-5)
            if max_shift < 1e-5:
                break

        return clusters

    @staticmethod
    def _balance_clusters_multi_constraints(clusters: list, vehicles: list) -> Tuple[list, list]:
        """
        Cân bằng tải trọng (Trọng lượng, Thể tích, Số lượng đơn tối đa, Bán kính giao hàng tối đa).
        Khắc phục triệt để việc nhồi quá nhiều đơn vào 1 xe hoặc bắt xe chạy gom quá xa.
        """
        if not clusters or not vehicles:
            return clusters, vehicles

        # 1. Sắp xếp danh sách xe giảm dần theo sức chứa
        sorted_vehicles = sorted(
            vehicles, 
            key=lambda v: (v.capacity or 999999, getattr(v, 'max_volume', None) or 999999), 
            reverse=True
        )

        # Cấu hình giới hạn số đơn tối đa theo thực tế vận hành
        MAX_ORDERS_MAP = {
            'MOTORBIKE': 20,
            'VAN': 50,
            'TRUCK': 60
        }

        capacities_weight = [v.capacity if v.capacity else 999999 for v in sorted_vehicles]
        capacities_volume = [getattr(v, 'max_volume', None) or 999999 for v in sorted_vehicles]
        capacities_orders = [
            MAX_ORDERS_MAP.get(str(getattr(v, 'vehicle_type', 'MOTORBIKE')).upper(), 30)
            for v in sorted_vehicles
        ]

        def get_cluster_loads(cluster):
            w = sum(p["order_obj"].demand or 1 for p in cluster)
            v = sum(getattr(p["order_obj"], 'volume', 0) or 0.1 for p in cluster)
            c = len(cluster)
            return w, v, c

        # 2. Sắp xếp danh sách cụm giảm dần theo tổng trọng lượng
        clusters = sorted(clusters, key=lambda c: get_cluster_loads(c)[0], reverse=True)

        changed = True
        max_balance_loops = 30

        # 3. Tiến hành Rebalance
        while changed and max_balance_loops > 0:
            changed = False
            max_balance_loops -= 1

            for i in range(len(clusters)):
                current_weight, current_volume, current_count = get_cluster_loads(clusters[i])

                unmovable_orders = set()  # Blacklist đơn hàng không thể chuyển đi đâu trong vòng lặp này

                # Điều kiện kiểm tra vượt ngưỡng (Trọng lượng, Thể tích hoặc Số đơn)
                while (current_weight > capacities_weight[i] or 
                       current_volume > capacities_volume[i] or 
                       current_count > capacities_orders[i]) and clusters[i]:

                    c_lat = sum(p["lat"] for p in clusters[i]) / len(clusters[i])
                    c_lon = sum(p["lon"] for p in clusters[i]) / len(clusters[i])

                    # Lấy các đơn chưa bị blacklist, xếp theo khoảng cách xa tâm cụm giảm dần
                    candidate_orders = [
                        p for p in clusters[i] 
                        if p["order_obj"].id not in unmovable_orders
                    ]

                    if not candidate_orders:
                        break

                    order_to_move = max(
                        candidate_orders,
                        key=lambda p: (p["lat"] - c_lat)**2 + (p["lon"] - c_lon)**2
                    )

                    o_weight = order_to_move["order_obj"].demand or 1
                    o_volume = getattr(order_to_move["order_obj"], 'volume', 0) or 0.1
                    moved = False

                    # Tìm cụm láng giềng còn sức chứa & thỏa mãn bán kính địa lý
                    for j in range(len(clusters)):
                        if i == j:
                            continue

                        # Rào cản bán kính: Không đẩy đơn sang cụm quá xa (> ~10km)
                        tj_lat = sum(p["lat"] for p in clusters[j]) / (len(clusters[j]) or 1)
                        tj_lon = sum(p["lon"] for p in clusters[j]) / (len(clusters[j]) or 1)
                        dist_to_j = math.sqrt((order_to_move["lat"] - tj_lat)**2 + (order_to_move["lon"] - tj_lon)**2)

                        if dist_to_j > 0.15:  # ~15km theo độ kinh/vĩ
                            continue

                        target_weight, target_volume, target_count = get_cluster_loads(clusters[j])

                        if (target_weight + o_weight <= capacities_weight[j] and 
                            target_volume + o_volume <= capacities_volume[j] and
                            target_count + 1 <= capacities_orders[j]):

                            clusters[i].remove(order_to_move)
                            clusters[j].append(order_to_move)

                            current_weight -= o_weight
                            current_volume -= o_volume
                            current_count -= 1
                            changed = True
                            moved = True
                            break

                    if not moved:
                        unmovable_orders.add(order_to_move["order_obj"].id)

        return clusters, sorted_vehicles

    @staticmethod
    def _build_forbidden_arcs(
        coordinates: list,
        orders_data: list,
        vehicles: list,
        db_restrictions: list,
        depot_working_start: int = 420,
        depot_working_end: int = 1260,
    ) -> dict:
        """
        Xây dựng tập hợp các arc bị cấm cho từng loại xe.

        Logic:
          Với mỗi cặp (from_node, to_node):
            Với mỗi restriction:
              1. Arc có cắt đường cấm (LineString) không?
              2. Nếu cắt → khung giờ có giao với giờ cấm không?
              3. Nếu giao → đánh dấu arc này là FORBIDDEN cho vehicle_type tương ứng.

        Trả về:
            {
              "TRUCK":     {(0, 2), (1, 3), ...},
              "VAN":       {(0, 5)},
              "MOTORBIKE": set(),
            }
        """
        if not db_restrictions or not coordinates or not orders_data:
            return {}

        # Khởi tạo forbidden_arcs cho từng vehicle_type xuất hiện trong fleet
        vehicle_types_in_fleet = set()
        for v in vehicles:
            vt = v.vehicle_type.value if hasattr(v.vehicle_type, "value") else str(v.vehicle_type)
            vehicle_types_in_fleet.add(vt.upper())

        forbidden_arcs: dict = {vt: set() for vt in vehicle_types_in_fleet}

        n = len(coordinates)

        for from_idx in range(n):
            from_coord = coordinates[from_idx]  # (lat, lon)

            for to_idx in range(n):
                if from_idx == to_idx:
                    continue

                to_coord = coordinates[to_idx]

                # Xác định khung giờ của node đích
                if to_idx == 0:
                    # Node 0 là depot
                    tw_start = depot_working_start
                    tw_end   = depot_working_end
                else:
                    order = orders_data[to_idx - 1]  # orders_data bắt đầu từ index 0
                    tw_start = order.get("window_start", 0)
                    tw_end   = order.get("window_end", 1440)

                for restriction in db_restrictions:
                    # Bước 1: Arc có cắt đường cấm?
                    if not arc_crosses_restriction(from_coord, to_coord, restriction):
                        continue

                    # Bước 2: Khung giờ có giao với giờ cấm?
                    if not time_windows_overlap(tw_start, tw_end, restriction.start_time, restriction.end_time):
                        continue

                    # Bước 3: Đánh dấu forbidden cho từng loại xe trong fleet
                    for vehicle in vehicles:
                        vt = vehicle.vehicle_type.value if hasattr(vehicle.vehicle_type, "value") else str(vehicle.vehicle_type)
                        vt = vt.upper()
                        if vt not in forbidden_arcs:
                            continue
                        if vehicle_matches_restriction(vt, vehicle.gross_weight, restriction):
                            forbidden_arcs[vt].add((from_idx, to_idx))

        total = sum(len(v) for v in forbidden_arcs.values())
        if total > 0:
            logger.info(f"Restriction check: {total} forbidden arcs built across {len(forbidden_arcs)} vehicle types.")

        return forbidden_arcs

    def _solve_for_subgroup(self, depot, vehicles: list, orders: list, db_restrictions: list, include_geometry: bool = True) -> Tuple[list, list]:
        """
        Hàm hỗ trợ tối ưu lộ trình cho một sub-group.
        Áp dụng K-Means Đa Xe (Multi-Vehicle Clustering) để cân bằng khả năng mở rộng và Time Window.
        """
        if not vehicles or not orders:
            return [], [{
                "order_code": o.code,
                "address": getattr(o, 'address', 'Hồ Chí Minh'),
                "demand": o.demand or 0,
                "reason": "Không có xe phù hợp trong nhóm",
            } for o in orders]

        routes = []
        unassigned_all = []

        # 1. Tính toán k (số vùng) động theo tổng tải trọng
        total_demand = sum(o.demand or 1 for o in orders)
        avg_capacity = sum(v.capacity or 999999 for v in vehicles) / len(vehicles) if vehicles else 999999
        k_estimated = math.ceil(total_demand / avg_capacity)
        
        # k không được vượt quá số xe, và ít nhất là 1
        k = max(1, min(len(vehicles), len(orders), k_estimated))

        # 2. Gom cụm K-Means
        points_to_cluster = [
            {"lat": o.latitude, "lon": o.longitude, "order_obj": o}
            for o in orders
        ]
        clustered_data = self._kmeans_spatiotemporal_clustering(points_to_cluster, k=k)

        # Tùy chọn: Gọi cân bằng tải để tránh cụm quá nhiều đơn
        clustered_data, sorted_vehicles = self._balance_clusters_multi_constraints(clustered_data, vehicles)

        # 3. Phân bổ đội xe (Dynamic Proportional Fleet Allocation)
        sorted_vehicles = sorted(
            vehicles, 
            key=lambda v: (v.capacity or 999999, getattr(v, 'max_volume', None) or 999999), 
            reverse=True
        )
        
        cluster_demand = [0] * k
        for i in range(k):
            if i < len(clustered_data):
                for p in clustered_data[i]:
                    order_obj = p["order_obj"]
                    cluster_demand[i] += (order_obj.demand or 1)
            
            if cluster_demand[i] == 0:
                cluster_demand[i] = 1

        allocated_cap = [0] * k
        fleet_pools = [[] for _ in range(k)]
        
        for vehicle in sorted_vehicles:
            cap = vehicle.capacity or 999999
            
            best_cluster = 0
            min_ratio = float('inf')
            
            for i in range(k):
                ratio = allocated_cap[i] / cluster_demand[i]
                if ratio < min_ratio:
                    min_ratio = ratio
                    best_cluster = i
                    
            fleet_pools[best_cluster].append(vehicle)
            allocated_cap[best_cluster] += cap

        # 4. Duyệt qua từng vùng và giải VRP toàn cục cho vùng đó
        for i in range(k):
            pool_vehicles = fleet_pools[i]
            cluster_orders_data = clustered_data[i] if i < len(clustered_data) else []
            
            if not pool_vehicles:
                continue
                
            if not cluster_orders_data:
                for vehicle in pool_vehicles:
                    routes.append({
                        "vehicle_id": vehicle.id,
                        "vehicle_code": vehicle.code,
                        "vehicle_type": vehicle.vehicle_type.value if hasattr(vehicle.vehicle_type, 'value') else str(vehicle.vehicle_type),
                        "weight_used": 0,
                        "weight_capacity": vehicle.capacity or 999999,
                        "distance": 0,
                        "duration": 0,
                        "route": [0, 0],
                        "orders": [],
                    })
                continue

            cluster_orders = [c["order_obj"] for c in cluster_orders_data]
            coordinates = [(depot.latitude, depot.longitude)] + [(o.latitude, o.longitude) for o in cluster_orders]

            matrix = OSRMService.get_distance_matrix(coordinates)
            distance_matrix = matrix["distances"]
            time_matrix = matrix.get("durations", [])

            vehicles_data = [{
                "id": vehicle.id,
                "vehicle_type": vehicle.vehicle_type.value if hasattr(vehicle.vehicle_type, "value") else str(vehicle.vehicle_type),
                "capacity": vehicle.capacity,
                "max_volume": getattr(vehicle, 'max_volume', None),
                "gross_weight": vehicle.gross_weight,
                "average_speed": vehicle.average_speed,
                "working_start": vehicle.working_start,
                "working_end": vehicle.working_end,
            } for vehicle in pool_vehicles]

            orders_data = [
                {
                    "id": o.id,
                    "code": o.code,
                    "latitude": o.latitude,
                    "longitude": o.longitude,
                    "demand": o.demand if o.demand is not None else 1,
                    "volume": getattr(o, 'volume', 0) or 0.0,
                    "service_time": getattr(o, 'service_time', 10),
                    "window_start": o.time_window_start if o.time_window_start is not None else 0,
                    "window_end": o.time_window_end if o.time_window_end is not None else 1440
                }
                for o in cluster_orders
            ]

            # Xây dựng forbidden arcs từ đường cấm trước khi gọi solver
            forbidden_arcs = self._build_forbidden_arcs(
                coordinates=coordinates,
                orders_data=orders_data,
                vehicles=pool_vehicles,
                db_restrictions=db_restrictions,
                depot_working_start=depot.working_start,
                depot_working_end=depot.working_end,
            )

            # 2 giây cho mỗi Vùng là đủ nhanh và hiệu quả cho VRP với 3-4 xe
            solver_results = RoutingSolver.solve(
                distance_matrix=distance_matrix,
                time_matrix=time_matrix,
                vehicles_data=vehicles_data,
                orders_data=orders_data,
                forbidden_arcs_per_type=forbidden_arcs,
                depot=0,
                time_limit=2, 
            )

            assigned_node_indices = set()

            if solver_results and len(solver_results) > 0:
                for vehicle_idx, best_route_data in enumerate(solver_results):
                    vehicle = pool_vehicles[vehicle_idx]
                    node_list = best_route_data["route"]
                    route_distance = best_route_data["distance"]

                    vehicle_orders = []
                    actual_route = [0, 0]
                    weight_used = 0

                    if len(node_list) > 2:
                        for index in node_list:
                            if index == 0:
                                continue
                            if index - 1 < len(cluster_orders):
                                assigned_node_indices.add(index)
                                o = cluster_orders[index - 1]
                                weight_used += (o.demand or 0)
                                vehicle_orders.append({
                                    "order_id": o.id,
                                    "order_code": o.code,
                                    "lat": o.latitude,
                                    "lon": o.longitude,
                                    "demand": o.demand or 0,
                                    "address": getattr(o, 'address', ''),
                                    "time_window": f"{o.time_window_start // 60:02d}:{o.time_window_start % 60:02d} - {o.time_window_end // 60:02d}:{o.time_window_end % 60:02d}",
                                })
                        actual_route = node_list

                    route_coords = [coordinates[node] for node in actual_route]
                    route_geo_data = OSRMService.get_route_geometry(route_coords) if len(route_coords) > 2 else {}
                    
                    if not include_geometry and "geometry" in route_geo_data:
                        del route_geo_data["geometry"]

                    routes.append({
                        "vehicle_id": vehicle.id,
                        "vehicle_code": vehicle.code,
                        "vehicle_type": vehicle.vehicle_type.value if hasattr(vehicle.vehicle_type, 'value') else str(vehicle.vehicle_type),
                        "weight_used": weight_used,
                        "weight_capacity": vehicle.capacity or 999999,
                        "distance": route_geo_data.get("distance", route_distance),
                        "duration": route_geo_data.get("duration", 0),
                        "route": actual_route,
                        "geometry": route_geo_data.get("geometry", {}),
                        "orders": vehicle_orders,
                    })

                # Xử lý đơn rớt của Vùng này
                for o_idx, o_obj in enumerate(cluster_orders):
                    node_id = o_idx + 1
                    if node_id not in assigned_node_indices:
                        unassigned_all.append({
                            "order_code": o_obj.code,
                            "address": getattr(o_obj, 'address', 'Hồ Chí Minh'),
                            "demand": o_obj.demand or 0,
                            "reason": "Vi phạm ràng buộc thời gian (Time Window)",
                        })
                        logger.warning(f"Order {o_obj.code} unassigned (dropped by solver).")
            else:
                logger.error(f"Pool solver returned no solution. All orders in zone unassigned.")
                for o_obj in cluster_orders:
                    unassigned_all.append({
                        "order_code": o_obj.code,
                        "address": getattr(o_obj, 'address', 'Hồ Chí Minh'),
                        "demand": o_obj.demand or 0,
                        "reason": "Solver không tìm được lộ trình khả thi (Vượt tải / Time Window)",
                    })

        return routes, unassigned_all

    def optimize(self, db: Session, include_geometry: bool = True) -> Dict[str, Any]:
        start_time = time.perf_counter()

        # -------------------------------------------------
        # 1. Load Data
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

        # -------------------------------------------------
        # 2. Tách luồng Đơn & Xe ở Tầng Input (Thực Tế Logistics)
        # -------------------------------------------------
        # Đơn nặng > 30kg hoặc Thể tích > 0.2m3 -> Gom sang luồng Xe Tải
        heavy_orders = [
            o for o in orders 
            if (o.demand or 0) > 20 or (getattr(o, 'volume', 0) or 0) > 0.4
        ]
        light_orders = [
            o for o in orders 
            if o not in heavy_orders
        ]

        # So sánh đúng với Enum (VehicleType là str Enum, .value = "TRUCK")
        truck_vehicles = [
            v for v in vehicles
            if (v.vehicle_type.value if hasattr(v.vehicle_type, 'value') else str(v.vehicle_type)) == 'TRUCK'
        ]
        light_vehicles = [
            v for v in vehicles
            if (v.vehicle_type.value if hasattr(v.vehicle_type, 'value') else str(v.vehicle_type)) != 'TRUCK'
        ]

        # Nếu có đơn nặng nhưng không có xe tải, chuyển đơn nặng sang nhóm xe máy/van để xử lý
        if heavy_orders and not truck_vehicles:
            light_orders.extend(heavy_orders)
            heavy_orders = []

        # Nếu có xe tải nhưng không có đơn nặng, điều phối xe tải chở hàng nhẹ để tận dụng
        if truck_vehicles and not heavy_orders:
            light_vehicles.extend(truck_vehicles)
            truck_vehicles = []

        # -------------------------------------------------
        # 3. Chạy Tối Ưu Lộ Trình Cho Cả 2 Luồng
        # -------------------------------------------------
        optimized_routes = []
        unassigned_orders_all = []

        # 3a. Luồng Xe Tải
        truck_routes, truck_unassigned = self._solve_for_subgroup(depot, truck_vehicles, heavy_orders, db_restrictions, include_geometry)
        optimized_routes.extend(truck_routes)
        unassigned_orders_all.extend(truck_unassigned)

        # 3b. Luồng Xe Máy / Xe Van
        light_routes, light_unassigned = self._solve_for_subgroup(depot, light_vehicles, light_orders, db_restrictions, include_geometry)
        optimized_routes.extend(light_routes)
        unassigned_orders_all.extend(light_unassigned)

        # -------------------------------------------------
        # 4. Return Summary & Benchmark
        # -------------------------------------------------
        elapsed_ms = round((time.perf_counter() - start_time) * 1000, 2)

        # Tính tổng số forbidden arcs được áp dụng (chỉ tính nhóm được chạy)
        # (giá trị này phản ánh đường cấm có ảnh hưởng thực sự vào việc tối ưu)
        restrictions_applied = sum(
            len(v) for v in (
                self._build_forbidden_arcs(
                    coordinates=[(depot.latitude, depot.longitude)] + [(o.latitude, o.longitude) for o in orders],
                    orders_data=[
                        {
                            "window_start": o.time_window_start if o.time_window_start is not None else 0,
                            "window_end": o.time_window_end if o.time_window_end is not None else 1440,
                        }
                        for o in orders
                    ],
                    vehicles=vehicles,
                    db_restrictions=db_restrictions,
                    depot_working_start=depot.working_start,
                    depot_working_end=depot.working_end,
                ).values()
            )
        ) if db_restrictions else 0

        return {
            "benchmark": {
                "framework": "FastAPI",
                "algorithm": "Google OR-Tools",
                "clustering": "Multi-Vehicle Spatiotemporal K-Means",
                "execution_time_ms": elapsed_ms,
                "solver_runs": len(vehicles),
            },
            "summary": {
                "depot": depot.code,
                "depot_lat": depot.latitude,
                "depot_lon": depot.longitude,
                "vehicle_count": len(vehicles),
                "order_count": len(orders),
                "unassigned_count": len(unassigned_orders_all),
                "cluster_count": len(vehicles),
                "restriction_count": len(db_restrictions),
                "restrictions_applied": restrictions_applied,
            },
            "unassigned_orders": unassigned_orders_all,
            "routes": optimized_routes,
        }