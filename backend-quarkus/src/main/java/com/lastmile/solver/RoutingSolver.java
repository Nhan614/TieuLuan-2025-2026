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
import java.util.Set;

public class RoutingSolver {

    static {
        Loader.loadNativeLibraries();
    }

    public static List<Map<String, Object>> solve(
            double[][] distanceMatrix,
            double[][] timeMatrix,
            List<Map<String, Object>> vehiclesData,
            List<Map<String, Object>> ordersData,
            Map<String, Set<String>> forbiddenArcsPerType,
            int depot,
            int timeLimitSec) {

        int numVehicles = vehiclesData.size();

        RoutingIndexManager manager = new RoutingIndexManager(
                distanceMatrix.length,
                numVehicles,
                depot
        );

        RoutingModel routing = new RoutingModel(manager);

        final long FORBIDDEN_COST = 999_999_999L;

        for (int vIdx = 0; vIdx < numVehicles; vIdx++) {
            String vtype = (String) vehiclesData.get(vIdx).getOrDefault("vehicle_type", "MOTORBIKE");
            Set<String> forbiddenSet = forbiddenArcsPerType != null ? forbiddenArcsPerType.getOrDefault(vtype, Set.of()) : Set.of();
            
            final double[][] matrix = distanceMatrix;
            
            int cbIdx = routing.registerTransitCallback((long fromIndex, long toIndex) -> {
                int fromNode = manager.indexToNode(fromIndex);
                int toNode = manager.indexToNode(toIndex);
                if (forbiddenSet.contains(fromNode + "-" + toNode)) {
                    return FORBIDDEN_COST;
                }
                return (long) matrix[fromNode][toNode];
            });
            
            routing.setArcCostEvaluatorOfVehicle(cbIdx, vIdx);
        }

        if (ordersData != null && !ordersData.isEmpty()) {
            long[] demands = new long[1 + ordersData.size()];
            demands[0] = 0;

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
                    0,
                    capacities,
                    true,
                    "Capacity"
            );
        }

        if (ordersData != null && !ordersData.isEmpty() && timeMatrix != null && timeMatrix.length > 0) {
            long horizon = 86400L;
            
            long[] serviceTimes = new long[1 + ordersData.size()];
            serviceTimes[0] = 0;
            
            for (int i = 0; i < ordersData.size(); i++) {
                Object serviceObj = ordersData.get(i).getOrDefault("service_time", 10);
                long serviceTimeMin = serviceObj instanceof Number ? ((Number) serviceObj).longValue() : 10L;
                serviceTimes[i + 1] = serviceTimeMin * 60L;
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
                    10800,
                    horizon,
                    false,
                    "Time"
            );
            RoutingDimension timeDimension = routing.getDimensionOrDie("Time");

            for (int i = 0; i < ordersData.size(); i++) {
                int node = i + 1;
                long index = manager.nodeToIndex(node);
                
                Object startObj = ordersData.get(i).getOrDefault("window_start", 0);
                Object endObj = ordersData.get(i).getOrDefault("window_end", 1440);
                
                long wStartMin = startObj instanceof Number ? ((Number) startObj).longValue() : 0L;
                long wEndMin = endObj instanceof Number ? ((Number) endObj).longValue() : 1440L;
                
                timeDimension.cumulVar(index).setRange(wStartMin * 60L, wEndMin * 60L);
            }

            for (int vehicleId = 0; vehicleId < numVehicles; vehicleId++) {
                long startIndex = routing.start(vehicleId);
                long endIndex = routing.end(vehicleId);
                
                Object vStartObj = vehiclesData.get(vehicleId).getOrDefault("working_start", 0);
                Object vEndObj = vehiclesData.get(vehicleId).getOrDefault("working_end", 1440);
                
                long vStartMin = vStartObj instanceof Number ? ((Number) vStartObj).longValue() : 0L;
                // long vEndMin = vEndObj instanceof Number ? ((Number) vEndObj).longValue() : 1440L;
                
                timeDimension.cumulVar(startIndex).setRange(vStartMin * 60L, horizon);
                timeDimension.cumulVar(endIndex).setRange(vStartMin * 60L, horizon);
            }
        }

        final long PENALTY = 1_000_000_000L;
        for (int nodeIdx = 1; nodeIdx < distanceMatrix.length; nodeIdx++) {
            long index = manager.nodeToIndex(nodeIdx);
            routing.addDisjunction(new long[]{index}, PENALTY);
        }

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
