package com.lastmile.solver;

import com.google.ortools.Loader;
import com.google.ortools.constraintsolver.Assignment;
import com.google.ortools.constraintsolver.FirstSolutionStrategy;
import com.google.ortools.constraintsolver.LocalSearchMetaheuristic;
import com.google.ortools.constraintsolver.RoutingIndexManager;
import com.google.ortools.constraintsolver.RoutingModel;
import com.google.ortools.constraintsolver.RoutingSearchParameters;
import com.google.ortools.constraintsolver.RoutingDimension;
import com.google.ortools.constraintsolver.main;
import com.google.protobuf.Duration;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * Google OR-Tools VRP Solver – mirror của routing_solver.py.
 *
 * <p>Thuật toán:
 * <ul>
 *   <li>First solution: PATH_CHEAPEST_ARC</li>
 *   <li>Local search: GUIDED_LOCAL_SEARCH</li>
 *   <li>Time limit: 2 giây</li>
 * </ul>
 */
public class RoutingSolver {

    // Load native OR-Tools library một lần khi class được nạp
    static {
        Loader.loadNativeLibraries();
    }

    /**
     * Giải bài toán VRP cho một cụm xe.
     *
     * @param distanceMatrix  Ma trận khoảng cách [n x n] tính bằng mét
     * @param vehiclesData    Danh sách thông tin xe [{capacity, ...}]
     * @param ordersData      Danh sách thông tin đơn hàng [{demand, ...}]
     * @param depot           Node index của kho (luôn = 0)
     * @param timeLimitSec    Giới hạn thời gian giải (giây)
     * @return Danh sách kết quả mỗi xe: {vehicle_index, route, distance}
     */
    public static List<Map<String, Object>> solve(
            double[][] distanceMatrix,
            double[][] timeMatrix,
            List<Map<String, Object>> vehiclesData,
            List<Map<String, Object>> ordersData,
            int depot,
            int timeLimitSec) {

        int numVehicles = vehiclesData.size();

        // =====================================================
        // Tạo RoutingIndexManager & RoutingModel
        // =====================================================
        RoutingIndexManager manager = new RoutingIndexManager(
                distanceMatrix.length,
                numVehicles,
                depot
        );

        RoutingModel routing = new RoutingModel(manager);

        // =====================================================
        // Distance Callback
        // =====================================================
        final double[][] matrix = distanceMatrix;

        final int transitCallbackIndex = routing.registerTransitCallback(
                (long fromIndex, long toIndex) -> {
                    int fromNode = manager.indexToNode(fromIndex);
                    int toNode = manager.indexToNode(toIndex);
                    return (long) matrix[fromNode][toNode];
                }
        );

        routing.setArcCostEvaluatorOfAllVehicles(transitCallbackIndex);

        // =====================================================
        // Capacity Constraint (mirror Python: capacity = 9999999)
        // =====================================================
        if (ordersData != null && !ordersData.isEmpty()) {
            long[] demands = new long[1 + ordersData.size()];
            demands[0] = 0; // Depot demand = 0

            for (int i = 0; i < ordersData.size(); i++) {
                Object demandObj = ordersData.get(i).getOrDefault("demand", 1);
                demands[i + 1] = demandObj instanceof Number ? ((Number) demandObj).longValue() : 1L;
            }

            long[] capacities = new long[numVehicles];
            for (int i = 0; i < numVehicles; i++) {
                Object capObj = vehiclesData.get(i).getOrDefault("capacity", 9999999);
                capacities[i] = capObj instanceof Number ? ((Number) capObj).longValue() : 9999999L;
            }

            final long[] demandsFinal = demands;
            final int demandCallbackIndex = routing.registerUnaryTransitCallback(
                    (long fromIndex) -> {
                        int fromNode = manager.indexToNode(fromIndex);
                        return demandsFinal[fromNode];
                    }
            );

            routing.addDimensionWithVehicleCapacity(
                    demandCallbackIndex,
                    0,          // slack = 0
                    capacities, // vehicle capacities
                    true,       // start cumul to zero
                    "Capacity"
            );
        }

        // =====================================================
        // Time Window
        // =====================================================
        if (ordersData != null && !ordersData.isEmpty() && timeMatrix != null && timeMatrix.length > 0) {
            long horizon = 86400L; // 24 hours in seconds
            
            long[] serviceTimes = new long[1 + ordersData.size()];
            serviceTimes[0] = 0; // Depot service time = 0
            
            for (int i = 0; i < ordersData.size(); i++) {
                Object serviceObj = ordersData.get(i).getOrDefault("service_time", 10);
                long serviceTimeMin = serviceObj instanceof Number ? ((Number) serviceObj).longValue() : 10L;
                serviceTimes[i + 1] = serviceTimeMin * 60L; // convert to seconds
            }

            final double[][] tMatrix = timeMatrix;
            final long[] sTimes = serviceTimes;
            
            final int timeCallbackIndex = routing.registerTransitCallback(
                    (long fromIndex, long toIndex) -> {
                        int fromNode = manager.indexToNode(fromIndex);
                        int toNode = manager.indexToNode(toIndex);
                        long travelTime = (long) tMatrix[fromNode][toNode];
                        return travelTime + sTimes[fromNode];
                    }
            );

            routing.addDimension(
                    timeCallbackIndex,
                    10800,      // slack max: 3 hours
                    horizon,    // capacity (max total time)
                    false,      // force start cumul to zero
                    "Time"
            );
            RoutingDimension timeDimension = routing.getDimensionOrDie("Time");

            // Set time windows for each order node
            for (int i = 0; i < ordersData.size(); i++) {
                int node = i + 1;
                long index = manager.nodeToIndex(node);
                
                Object startObj = ordersData.get(i).getOrDefault("window_start", 0);
                Object endObj = ordersData.get(i).getOrDefault("window_end", 1440);
                
                long wStartMin = startObj instanceof Number ? ((Number) startObj).longValue() : 0L;
                long wEndMin = endObj instanceof Number ? ((Number) endObj).longValue() : 1440L;
                
                timeDimension.cumulVar(index).setRange(wStartMin * 60L, wEndMin * 60L);
            }

            // Set time windows for each vehicle at depot
            for (int vehicleId = 0; vehicleId < numVehicles; vehicleId++) {
                long startIndex = routing.start(vehicleId);
                long endIndex = routing.end(vehicleId);
                
                Object vStartObj = vehiclesData.get(vehicleId).getOrDefault("working_start", 0);
                Object vEndObj = vehiclesData.get(vehicleId).getOrDefault("working_end", 1440);
                
                long vStartMin = vStartObj instanceof Number ? ((Number) vStartObj).longValue() : 0L;
                long vEndMin = vEndObj instanceof Number ? ((Number) vEndObj).longValue() : 1440L;
                
                timeDimension.cumulVar(startIndex).setRange(vStartMin * 60L, vEndMin * 60L);
                timeDimension.cumulVar(endIndex).setRange(vStartMin * 60L, vEndMin * 60L);
            }
        }

        // =====================================================
        // Search Parameters – giống hệt Python config
        // =====================================================
        RoutingSearchParameters searchParameters = main.defaultRoutingSearchParameters()
                .toBuilder()
                .setFirstSolutionStrategy(FirstSolutionStrategy.Value.PARALLEL_CHEAPEST_INSERTION)
                .setLocalSearchMetaheuristic(LocalSearchMetaheuristic.Value.GUIDED_LOCAL_SEARCH)
                .setTimeLimit(Duration.newBuilder().setSeconds(timeLimitSec).build())
                .build();

        Assignment solution = routing.solveWithParameters(searchParameters);

        if (solution == null) {
            return List.of();
        }

        // =====================================================
        // Trích xuất kết quả
        // =====================================================
        List<Map<String, Object>> routes = new ArrayList<>();

        for (int vehicleId = 0; vehicleId < numVehicles; vehicleId++) {
            long index = routing.start(vehicleId);
            List<Integer> route = new ArrayList<>();
            long distance = 0;

            while (!routing.isEnd(index)) {
                int node = manager.indexToNode(index);
                route.add(node);

                long previousIndex = index;
                index = solution.value(routing.nextVar(index));
                distance += routing.getArcCostForVehicle(previousIndex, index, vehicleId);
            }

            // Thêm node cuối (quay về Depot)
            route.add(manager.indexToNode(index));

            Map<String, Object> routeResult = new HashMap<>();
            routeResult.put("vehicle_index", vehicleId);
            routeResult.put("route", route);
            routeResult.put("distance", distance);
            routes.add(routeResult);
        }

        return routes;
    }
}
