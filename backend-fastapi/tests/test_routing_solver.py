from app.solver.routing_solver import RoutingSolver
import time

start = time.perf_counter()


distance_matrix = [
    [0, 10, 15, 20],
    [10, 0, 35, 25],
    [15, 35, 0, 30],
    [20, 25, 30, 0],
]

routes = RoutingSolver.solve(
    distance_matrix=distance_matrix,
    num_vehicles=2,
)

end = time.perf_counter()

print(routes)
print(f"Time: {(end-start)*1000:.2f} ms")