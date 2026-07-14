from ortools.constraint_solver import pywrapcp
from ortools.constraint_solver import routing_enums_pb2


class RoutingSolver:

    @staticmethod
    def solve(
        distance_matrix,
        num_vehicles=1,
        depot=0,
        time_limit=1,
    ):
        """
        Solve Vehicle Routing Problem.
        """

        manager = pywrapcp.RoutingIndexManager(
            len(distance_matrix),
            num_vehicles,
            depot,
        )

        routing = pywrapcp.RoutingModel(manager)

        def distance_callback(from_index, to_index):
            from_node = manager.IndexToNode(from_index)
            to_node = manager.IndexToNode(to_index)

            return int(
                distance_matrix[from_node][to_node]
            )

        transit_callback = routing.RegisterTransitCallback(
            distance_callback
        )

        routing.SetArcCostEvaluatorOfAllVehicles(
            transit_callback
        )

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
            return None

        routes = []

        for vehicle_id in range(num_vehicles):

            index = routing.Start(vehicle_id)

            route = []

            while not routing.IsEnd(index):

                route.append(
                    manager.IndexToNode(index)
                )

                index = solution.Value(
                    routing.NextVar(index)
                )

            route.append(
                manager.IndexToNode(index)
            )

            routes.append(route)

        return routes