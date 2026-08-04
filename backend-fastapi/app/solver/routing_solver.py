from ortools.constraint_solver import pywrapcp
from ortools.constraint_solver import routing_enums_pb2


class RoutingSolver:
    """
    Google OR-Tools Vehicle Routing Solver.
    """

    @staticmethod
    def solve(
        distance_matrix: list[list[float]],
        vehicles_data: list[dict],
        time_matrix: list[list[float]] | None = None,
        orders_data: list[dict] | None = None,
        forbidden_arcs_per_type: dict | None = None,
        depot: int = 0,
        time_limit: int = 2,
    ):
        """
        Google OR-Tools VRP Solver với hỗ trợ Forbidden Arc (đường cấm).

        forbidden_arcs_per_type: dict có dạng
            { "TRUCK": {(from_node, to_node), ...}, "VAN": {...} }
        → Với mỗi xe, arc trong tập forbidden sẽ có cost = 999_999_999
           (buộc solver tìm đường vòng hoặc bỏ node nếu không có đường nào khác).
        """

        num_vehicles = len(vehicles_data)

        manager = pywrapcp.RoutingIndexManager(
            len(distance_matrix),
            num_vehicles,
            depot,
        )

        routing = pywrapcp.RoutingModel(manager)

        # =====================================================
        # Arc Cost: Per-Vehicle (hỗ trợ Forbidden Arc)
        # =====================================================

        FORBIDDEN_COST = 999_999_999  # Cost vô cực — bị cấm

        def make_distance_callback(forbidden_set: set):
            """Tạo callback riêng cho từng xe, có tích hợp forbidden arcs."""
            def callback(from_index, to_index):
                from_node = manager.IndexToNode(from_index)
                to_node   = manager.IndexToNode(to_index)
                if (from_node, to_node) in forbidden_set:
                    return FORBIDDEN_COST
                return int(distance_matrix[from_node][to_node])
            return callback

        for v_idx, vehicle in enumerate(vehicles_data):
            vtype = (vehicle.get("vehicle_type") or "MOTORBIKE").upper()
            forbidden_set = (
                forbidden_arcs_per_type.get(vtype, set())
                if forbidden_arcs_per_type else set()
            )
            cb_idx = routing.RegisterTransitCallback(make_distance_callback(frozen := frozenset(forbidden_set)))
            routing.SetArcCostEvaluatorOfVehicle(cb_idx, v_idx)

        # =====================================================
        # Capacity (Optional)
        # =====================================================

        if orders_data is not None:

            demands = [0]

            for order in orders_data:
                demands.append(order.get("demand", 1))

            capacities = []

            for vehicle in vehicles_data:
                capacities.append(
                    vehicle.get("capacity", 999999)
                )

            def demand_callback(from_index):

                node = manager.IndexToNode(from_index)

                return demands[node]

            demand_callback_index = routing.RegisterUnaryTransitCallback(
                demand_callback
            )

            routing.AddDimensionWithVehicleCapacity(
                demand_callback_index,
                0,
                capacities,
                True,
                "Capacity",
            )

        # =====================================================
        # Time Window
        # =====================================================

        if orders_data is not None and time_matrix is not None and len(time_matrix) > 0:
            
            horizon = 86400  # 24 hours in seconds
            service_times = [0]
            
            for order in orders_data:
                # time units to seconds
                service_times.append(int(order.get("service_time", 10) * 60))

            def time_callback(from_index, to_index):
                from_node = manager.IndexToNode(from_index)
                to_node = manager.IndexToNode(to_index)
                travel_time = int(time_matrix[from_node][to_node])
                return travel_time + service_times[from_node]

            time_callback_index = routing.RegisterTransitCallback(time_callback)

            routing.AddDimension(
                time_callback_index,
                10800,  # Max wait time (slack): 3 hours
                horizon,  # Max total time per vehicle
                False,  # Don't force start cumul to zero
                "Time",
            )
            time_dimension = routing.GetDimensionOrDie("Time")

            # Set Time Windows for each order node
            for i, order in enumerate(orders_data):
                node = i + 1  # Node 0 is depot, orders start from 1
                index = manager.NodeToIndex(node)
                w_start = int(order.get("window_start", 0) * 60)
                w_end = int(order.get("window_end", 1440) * 60)
                time_dimension.CumulVar(index).SetRange(w_start, w_end)

            # Set Time Windows for each vehicle at the Depot
            for vehicle_id, vehicle in enumerate(vehicles_data):
                start_index = routing.Start(vehicle_id)
                end_index = routing.End(vehicle_id)
                v_start = int(vehicle.get("working_start", 0) * 60)
                v_end = int(vehicle.get("working_end", 1440) * 60)

                # Xe bắt đầu trong khung giờ làm việc
                time_dimension.CumulVar(start_index).SetRange(v_start, v_end)
                # Xe được phép về kho bất kỳ lúc nào trong horizon
                # (không ép về trước working_end để tránh solver fail)
                time_dimension.CumulVar(end_index).SetRange(v_start, horizon)

        # =====================================================
        # Disjunction: Cho phép bỏ qua node với penalty cao
        # Không có bước này, OR-Tools bắt buộc GHÉ THĂM tất cả node.
        # Nếu 1 đơn có time window không khả thi -> toàn cluster fail.
        # Với AddDisjunction: solver ưu tiên ghé, nếu không thể thì bỏ (trả penalty).
        # =====================================================
        PENALTY = 1_000_000_000  # Penalty rất cao để solver luôn ưu tiên ghé thăm
        for node_idx in range(1, len(distance_matrix)):  # bỏ node 0 (depot)
            index = manager.NodeToIndex(node_idx)
            routing.AddDisjunction([index], PENALTY)

        search_parameters = (
            pywrapcp.DefaultRoutingSearchParameters()
        )

        search_parameters.first_solution_strategy = (
            routing_enums_pb2.FirstSolutionStrategy.PARALLEL_CHEAPEST_INSERTION
        )

        search_parameters.local_search_metaheuristic = (
            routing_enums_pb2.LocalSearchMetaheuristic.GUIDED_LOCAL_SEARCH
        )

        search_parameters.time_limit.seconds = time_limit

        solution = routing.SolveWithParameters(
            search_parameters
        )

        if solution is None:
            return []

        routes = []

        for vehicle_id in range(num_vehicles):

            index = routing.Start(vehicle_id)

            route = []
            dropped_nodes = []

            distance = 0

            while not routing.IsEnd(index):

                node = manager.IndexToNode(index)

                route.append(node)

                previous = index

                index = solution.Value(
                    routing.NextVar(index)
                )

                distance += routing.GetArcCostForVehicle(
                    previous,
                    index,
                    vehicle_id,
                )

            route.append(
                manager.IndexToNode(index)
            )

            # Phát hiện các node bị drop (không xuất hiện trong route)
            visited_nodes = set(route)
            for node_idx in range(1, len(distance_matrix)):
                if node_idx not in visited_nodes:
                    dropped_nodes.append(node_idx)

            routes.append(
                {
                    "vehicle_index": vehicle_id,
                    "route": route,
                    "distance": distance,
                    "dropped_nodes": dropped_nodes,
                }
            )

        return routes