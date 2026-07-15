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
        orders_data: list[dict] | None = None,
        db_restrictions: list | None = None,
        depot: int = 0,
        time_limit: int = 2,
    ):

        num_vehicles = len(vehicles_data)

        manager = pywrapcp.RoutingIndexManager(
            len(distance_matrix),
            num_vehicles,
            depot,
        )

        routing = pywrapcp.RoutingModel(manager)

        # =====================================================
        # Distance Callback
        # =====================================================

        def distance_callback(from_index, to_index):

            from_node = manager.IndexToNode(from_index)
            to_node = manager.IndexToNode(to_index)

            return int(distance_matrix[from_node][to_node])

        transit_callback = routing.RegisterTransitCallback(
            distance_callback
        )

        routing.SetArcCostEvaluatorOfAllVehicles(
            transit_callback
        )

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
        # TODO
        # =====================================================

        # =====================================================
        # Region Restriction
        # TODO
        # =====================================================

        search_parameters = (
            pywrapcp.DefaultRoutingSearchParameters()
        )

        search_parameters.first_solution_strategy = (
            routing_enums_pb2.FirstSolutionStrategy.PATH_CHEAPEST_ARC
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

            routes.append(
                {
                    "vehicle_index": vehicle_id,
                    "route": route,
                    "distance": distance,
                }
            )

        return routes