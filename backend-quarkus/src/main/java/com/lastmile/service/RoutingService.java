package com.lastmile.service;

import com.lastmile.entity.Depot;
import com.lastmile.entity.Order;
import com.lastmile.entity.RegionRestriction;
import com.lastmile.entity.Vehicle;
import com.lastmile.repository.DepotRepository;
import com.lastmile.repository.OrderRepository;
import com.lastmile.repository.RegionRestrictionRepository;
import com.lastmile.repository.VehicleRepository;
import com.lastmile.solver.RoutingSolver;
import jakarta.enterprise.context.ApplicationScoped;
import jakarta.inject.Inject;
import jakarta.transaction.Transactional;

import java.util.*;
import java.util.stream.Collectors;

/**
 * Dịch vụ tối ưu hóa tuyến giao hàng – mirror của routing_service.py.
 */
@ApplicationScoped
public class RoutingService {

    private static final int KMEANS_MAX_ITERS = 30; // updated to match python

    @Inject
    DepotRepository depotRepository;

    @Inject
    VehicleRepository vehicleRepository;

    @Inject
    OrderRepository orderRepository;

    @Inject
    RegionRestrictionRepository restrictionRepository;

    @Inject
    OsrmService osrmService;

    // =========================================================
    // K-Means Clustering Spatiotemporal
    // =========================================================
    @SuppressWarnings("unchecked")
    static List<List<Map<String, Object>>> kMeansSpatiotemporalClustering(List<Map<String, Object>> points, int k) {
        if (points == null || points.isEmpty() || k <= 0)
            return List.of();

        if (points.size() <= k) {
            List<List<Map<String, Object>>> result = new ArrayList<>();
            for (Map<String, Object> p : points) {
                List<Map<String, Object>> cluster = new ArrayList<>();
                cluster.add(p);
                result.add(cluster);
            }
            while (result.size() < k)
                result.add(new ArrayList<>());
            return result;
        }

        // 1. Trích xuất features thô
        double minLat = Double.MAX_VALUE, maxLat = -Double.MAX_VALUE;
        double minLon = Double.MAX_VALUE, maxLon = -Double.MAX_VALUE;
        double minTw = Double.MAX_VALUE, maxTw = -Double.MAX_VALUE;

        for (Map<String, Object> p : points) {
            double lat = ((Number) p.get("lat")).doubleValue();
            double lon = ((Number) p.get("lon")).doubleValue();
            Order o = (Order) p.get("order");
            double tw = o.timeWindowStart != null ? o.timeWindowStart : 450;

            if (lat < minLat)
                minLat = lat;
            if (lat > maxLat)
                maxLat = lat;
            if (lon < minLon)
                minLon = lon;
            if (lon > maxLon)
                maxLon = lon;
            if (tw < minTw)
                minTw = tw;
            if (tw > maxTw)
                maxTw = tw;
        }

        double rangeLat = (maxLat - minLat) == 0 ? 1.0 : (maxLat - minLat);
        double rangeLon = (maxLon - minLon) == 0 ? 1.0 : (maxLon - minLon);
        double rangeTw = (maxTw - minTw) == 0 ? 1.0 : (maxTw - minTw);

        double W_GEO = 0.7;
        double W_TIME = 0.3;

        List<double[]> normFeatures = new ArrayList<>();
        for (Map<String, Object> p : points) {
            double lat = ((Number) p.get("lat")).doubleValue();
            double lon = ((Number) p.get("lon")).doubleValue();
            Order o = (Order) p.get("order");
            double tw = o.timeWindowStart != null ? o.timeWindowStart : 450;

            double nLat = ((lat - minLat) / rangeLat) * W_GEO;
            double nLon = ((lon - minLon) / rangeLon) * W_GEO;
            double nTw = ((tw - minTw) / rangeTw) * W_TIME;

            normFeatures.add(new double[] { nLat, nLon, nTw });
        }

        // Init Centroids bằng Random.sample kiểu python (lấy ngẫu nhiên k phần tử)
        List<Integer> indices = new ArrayList<>();
        for (int i = 0; i < points.size(); i++)
            indices.add(i);
        Collections.shuffle(indices, new Random(42L));

        List<double[]> centroids = new ArrayList<>();
        for (int i = 0; i < k; i++) {
            centroids.add(normFeatures.get(indices.get(i)));
        }

        List<List<Map<String, Object>>> clusters = new ArrayList<>();

        for (int iter = 0; iter < KMEANS_MAX_ITERS; iter++) {
            clusters = new ArrayList<>();
            for (int i = 0; i < k; i++)
                clusters.add(new ArrayList<>());

            for (int idx = 0; idx < normFeatures.size(); idx++) {
                double[] feat = normFeatures.get(idx);
                double minDist = Double.MAX_VALUE;
                int bestC = 0;

                for (int cIdx = 0; cIdx < k; cIdx++) {
                    double[] cFeat = centroids.get(cIdx);
                    double dist = Math.pow(feat[0] - cFeat[0], 2) + Math.pow(feat[1] - cFeat[1], 2)
                            + Math.pow(feat[2] - cFeat[2], 2);
                    if (dist < minDist) {
                        minDist = dist;
                        bestC = cIdx;
                    }
                }
                clusters.get(bestC).add(points.get(idx));
            }

            List<double[]> newCentroids = new ArrayList<>();
            double maxShift = 0.0;

            for (int cIdx = 0; cIdx < k; cIdx++) {
                List<Map<String, Object>> cPoints = clusters.get(cIdx);
                if (cPoints.isEmpty()) {
                    newCentroids.add(centroids.get(cIdx));
                    continue;
                }

                double avgLat = 0, avgLon = 0, avgTw = 0;
                int count = 0;

                for (Map<String, Object> p : cPoints) {
                    int idx = points.indexOf(p);
                    avgLat += normFeatures.get(idx)[0];
                    avgLon += normFeatures.get(idx)[1];
                    avgTw += normFeatures.get(idx)[2];
                    count++;
                }

                double[] newC = new double[] { avgLat / count, avgLon / count, avgTw / count };
                double[] oldC = centroids.get(cIdx);

                double shift = Math.sqrt(Math.pow(newC[0] - oldC[0], 2) + Math.pow(newC[1] - oldC[1], 2)
                        + Math.pow(newC[2] - oldC[2], 2));
                if (shift > maxShift)
                    maxShift = shift;

                newCentroids.add(newC);
            }

            centroids = newCentroids;
            if (maxShift < 1e-5)
                break;
        }

        return clusters;
    }

    // =========================================================
    // Balance Clusters
    // =========================================================

    private double getOrderVolume(Order o) {
        return o.volume != null ? o.volume : 0.1;
    }

    private double getVehicleMaxVolume(Vehicle v) {
        return v.maxVolume != null ? v.maxVolume : 999999.0;
    }

    private int getClusterWeight(List<Map<String, Object>> cluster) {
        return cluster.stream().mapToInt(p -> {
            Order o = (Order) p.get("order");
            return o.demand != null ? o.demand : 1;
        }).sum();
    }

    private double getClusterVolume(List<Map<String, Object>> cluster) {
        return cluster.stream().mapToDouble(p -> getOrderVolume((Order) p.get("order"))).sum();
    }

    private void balanceClustersMultiConstraints(List<List<Map<String, Object>>> clusters, List<Vehicle> vehicles) {
        if (clusters.isEmpty() || vehicles.isEmpty())
            return;

        // 1. Sắp xếp danh sách xe giảm dần theo sức chứa và thể tích
        vehicles.sort((v1, v2) -> {
            long cap1 = v1.capacity != null ? v1.capacity : 999999L;
            long cap2 = v2.capacity != null ? v2.capacity : 999999L;
            if (cap1 != cap2) return Long.compare(cap2, cap1);
            
            double vol1 = getVehicleMaxVolume(v1);
            double vol2 = getVehicleMaxVolume(v2);
            return Double.compare(vol2, vol1);
        });

        // 2. Sắp xếp danh sách cụm giảm dần theo tổng trọng lượng
        clusters.sort((c1, c2) -> {
            int w1 = getClusterWeight(c1);
            int w2 = getClusterWeight(c2);
            return Integer.compare(w2, w1);
        });

        Map<String, Integer> MAX_ORDERS_MAP = Map.of(
                "MOTORBIKE", 20,
                "VAN", 50,
                "TRUCK", 60);

        List<Integer> capWeight = vehicles.stream().map(v -> v.capacity != null ? v.capacity : 999999)
                .collect(Collectors.toList());
        List<Double> capVolume = vehicles.stream().map(v -> getVehicleMaxVolume(v)).collect(Collectors.toList());
        List<Integer> capOrders = vehicles.stream().map(v -> MAX_ORDERS_MAP.getOrDefault(v.vehicleType.name(), 30))
                .collect(Collectors.toList());

        boolean changed = true;
        int maxBalanceLoops = 30;

        while (changed && maxBalanceLoops > 0) {
            changed = false;
            maxBalanceLoops--;

            for (int i = 0; i < clusters.size(); i++) {
                List<Map<String, Object>> clusterI = clusters.get(i);
                int currentWeight = getClusterWeight(clusterI);
                double currentVolume = getClusterVolume(clusterI);
                int currentCount = clusterI.size();

                Set<Integer> unmovableOrders = new HashSet<>();

                while ((currentWeight > capWeight.get(i) || currentVolume > capVolume.get(i)
                        || currentCount > capOrders.get(i)) && !clusterI.isEmpty()) {

                    double cLat = clusterI.stream().mapToDouble(p -> ((Number) p.get("lat")).doubleValue()).average()
                            .orElse(0);
                    double cLon = clusterI.stream().mapToDouble(p -> ((Number) p.get("lon")).doubleValue()).average()
                            .orElse(0);

                    Map<String, Object> orderToMove = null;
                    double maxDistToCenter = -1;

                    for (Map<String, Object> p : clusterI) {
                        Order o = (Order) p.get("order");
                        if (!unmovableOrders.contains(o.id)) {
                            double lat = ((Number) p.get("lat")).doubleValue();
                            double lon = ((Number) p.get("lon")).doubleValue();
                            double dist = Math.pow(lat - cLat, 2) + Math.pow(lon - cLon, 2);
                            if (dist > maxDistToCenter) {
                                maxDistToCenter = dist;
                                orderToMove = p;
                            }
                        }
                    }

                    if (orderToMove == null)
                        break;

                    Order oObj = (Order) orderToMove.get("order");
                    int oWeight = oObj.demand != null ? oObj.demand : 1;
                    double oVolume = getOrderVolume(oObj);
                    boolean moved = false;

                    double moveLat = ((Number) orderToMove.get("lat")).doubleValue();
                    double moveLon = ((Number) orderToMove.get("lon")).doubleValue();

                    for (int j = 0; j < clusters.size(); j++) {
                        if (i == j)
                            continue;

                        List<Map<String, Object>> clusterJ = clusters.get(j);
                        double tjLat = clusterJ.isEmpty() ? 0
                                : clusterJ.stream().mapToDouble(p -> ((Number) p.get("lat")).doubleValue()).average()
                                        .orElse(0);
                        double tjLon = clusterJ.isEmpty() ? 0
                                : clusterJ.stream().mapToDouble(p -> ((Number) p.get("lon")).doubleValue()).average()
                                        .orElse(0);

                        if (!clusterJ.isEmpty()) {
                            double distToJ = Math.sqrt(Math.pow(moveLat - tjLat, 2) + Math.pow(moveLon - tjLon, 2));
                            if (distToJ > 0.15)
                                continue;
                        }

                        int targetWeight = getClusterWeight(clusterJ);
                        double targetVolume = getClusterVolume(clusterJ);
                        int targetCount = clusterJ.size();

                        if (targetWeight + oWeight <= capWeight.get(j) &&
                                targetVolume + oVolume <= capVolume.get(j) &&
                                targetCount + 1 <= capOrders.get(j)) {

                            clusterI.remove(orderToMove);
                            clusterJ.add(orderToMove);

                            currentWeight -= oWeight;
                            currentVolume -= oVolume;
                            currentCount--;

                            changed = true;
                            moved = true;
                            break;
                        }
                    }

                    if (!moved) {
                        unmovableOrders.add(oObj.id);
                    }
                }
            }
        }
    }

    // =========================================================
    // Forbidden Arcs
    // =========================================================

    private Map<String, Set<String>> buildForbiddenArcs(
            List<double[]> coordinates,
            List<Order> orders,
            List<Vehicle> vehicles,
            List<RegionRestriction> dbRestrictions,
            int depotWorkingStart,
            int depotWorkingEnd) {
        Map<String, Set<String>> forbiddenArcs = new HashMap<>();
        for (Vehicle v : vehicles) {
            forbiddenArcs.putIfAbsent(v.vehicleType.name(), new HashSet<>());
        }

        if (dbRestrictions == null || dbRestrictions.isEmpty() || coordinates.isEmpty() || orders.isEmpty()) {
            return forbiddenArcs;
        }

        int n = coordinates.size();
        for (int fromIdx = 0; fromIdx < n; fromIdx++) {
            double[] fromCoord = coordinates.get(fromIdx);

            for (int toIdx = 0; toIdx < n; toIdx++) {
                if (fromIdx == toIdx)
                    continue;
                double[] toCoord = coordinates.get(toIdx);

                int twStart = (toIdx == 0) ? depotWorkingStart
                        : (orders.get(toIdx - 1).timeWindowStart != null ? orders.get(toIdx - 1).timeWindowStart : 0);
                int twEnd = (toIdx == 0) ? depotWorkingEnd
                        : (orders.get(toIdx - 1).timeWindowEnd != null ? orders.get(toIdx - 1).timeWindowEnd : 1440);

                for (RegionRestriction restriction : dbRestrictions) {
                    if (!RestrictionUtils.arcCrossesRestriction(fromCoord, toCoord, restriction))
                        continue;
                    if (!RestrictionUtils.timeWindowsOverlap(twStart, twEnd, restriction.startTime,
                            restriction.endTime))
                        continue;

                    for (Vehicle vehicle : vehicles) {
                        String vt = vehicle.vehicleType.name();
                        if (!forbiddenArcs.containsKey(vt))
                            continue;
                        if (RestrictionUtils.vehicleMatchesRestriction(vt,
                                vehicle.grossWeight != null ? vehicle.grossWeight : 0, restriction)) {
                            forbiddenArcs.get(vt).add(fromIdx + "-" + toIdx);
                        }
                    }
                }
            }
        }
        return forbiddenArcs;
    }

    private class SubgroupResult {
        List<Map<String, Object>> routes = new ArrayList<>();
        List<Map<String, Object>> unassigned = new ArrayList<>();
        int osrmRequests = 0;
        int restrictionsApplied = 0;
    }

    private SubgroupResult solveForSubgroup(Depot depot, List<Vehicle> vehicles, List<Order> orders,
            List<RegionRestriction> dbRestrictions, boolean includeGeometry) {
        SubgroupResult result = new SubgroupResult();
        if (vehicles.isEmpty() || orders.isEmpty()) {
            for (Order o : orders) {
                result.unassigned.add(Map.of(
                        "order_code", o.code,
                        "address", o.address != null ? o.address : "Hồ Chí Minh",
                        "demand", o.demand != null ? o.demand : 0,
                        "reason", "Không có xe phù hợp trong nhóm"));
            }
            return result;
        }

        long totalDemand = orders.stream().mapToLong(o -> o.demand != null ? o.demand : 1).sum();
        double avgCapacity = vehicles.stream().mapToLong(v -> v.capacity != null ? v.capacity : 999999L).average()
                .orElse(999999.0);
        int kEstimated = (int) Math.ceil(totalDemand / avgCapacity);
        int k = Math.max(1, Math.min(Math.min(vehicles.size(), orders.size()), kEstimated));
        List<Map<String, Object>> pointsToCluster = new ArrayList<>();
        for (Order o : orders) {
            Map<String, Object> point = new HashMap<>();
            point.put("lat", o.latitude);
            point.put("lon", o.longitude);
            point.put("order", o);
            pointsToCluster.add(point);
        }

        List<List<Map<String, Object>>> clusteredData = kMeansSpatiotemporalClustering(pointsToCluster, k);
        balanceClustersMultiConstraints(clusteredData, vehicles);

        vehicles.sort((v1, v2) -> {
            long cap1 = v1.capacity != null ? v1.capacity : 999999L;
            long cap2 = v2.capacity != null ? v2.capacity : 999999L;
            return Long.compare(cap2, cap1);
        });

        // --- Bắt đầu: Dynamic Proportional Fleet Allocation ---
        long[] clusterDemand = new long[k];
        for (int i = 0; i < k; i++) {
            if (i < clusteredData.size()) {
                for (Map<String, Object> p : clusteredData.get(i)) {
                    Order o = (Order) p.get("order");
                    clusterDemand[i] += (o.demand != null) ? o.demand : 1;
                }
            }
        }

        long[] allocatedCap = new long[k];
        List<List<Vehicle>> fleetPools = new ArrayList<>();
        for (int i = 0; i < k; i++) {
            fleetPools.add(new ArrayList<>());
            if (clusterDemand[i] == 0) clusterDemand[i] = 1; // Tránh chia 0
        }

        for (Vehicle v : vehicles) {
            long cap = (v.capacity != null) ? v.capacity : 999999L;
            int bestCluster = 0;
            double minRatio = Double.MAX_VALUE;
            
            // Tìm cụm "đói xe nhất" (Tỷ lệ: Đã Cấp / Nhu Cầu là thấp nhất)
            for (int i = 0; i < k; i++) {
                double ratio = (double) allocatedCap[i] / clusterDemand[i];
                if (ratio < minRatio) {
                    minRatio = ratio;
                    bestCluster = i;
                }
            }
            fleetPools.get(bestCluster).add(v);
            allocatedCap[bestCluster] += cap;
        }
        // --- Kết thúc: Dynamic Proportional Fleet Allocation ---

        for (int i = 0; i < k; i++) {
            List<Vehicle> poolVehicles = fleetPools.get(i);
            List<Map<String, Object>> clusterOrdersData = (i < clusteredData.size()) ? clusteredData.get(i) : List.of();

            if (poolVehicles.isEmpty())
                continue;

            if (clusterOrdersData.isEmpty()) {
                for (Vehicle vehicle : poolVehicles) {
                    Map<String, Object> emptyRoute = new HashMap<>();
                    emptyRoute.put("vehicle_id", vehicle.id);
                    emptyRoute.put("vehicle_code", vehicle.code);
                    emptyRoute.put("vehicle_type", vehicle.vehicleType.name());
                    emptyRoute.put("weight_used", 0);
                    emptyRoute.put("weight_capacity", vehicle.capacity != null ? vehicle.capacity : 999999L);
                    emptyRoute.put("distance", 0.0);
                    emptyRoute.put("duration", 0.0);
                    emptyRoute.put("route", List.of(0, 0));
                    emptyRoute.put("geometry", Map.of());
                    emptyRoute.put("orders", List.of());
                    result.routes.add(emptyRoute);
                }
                continue;
            }

            List<Order> clusterOrders = new ArrayList<>();
            for (Map<String, Object> p : clusterOrdersData)
                clusterOrders.add((Order) p.get("order"));

            List<double[]> coordinates = new ArrayList<>();
            coordinates.add(new double[] { depot.latitude, depot.longitude });
            for (Order o : clusterOrders)
                coordinates.add(new double[] { o.latitude, o.longitude });

            Map<String, double[][]> osrmMatrix = osrmService.getDistanceMatrix(coordinates);
            double[][] distanceMatrix = osrmMatrix.get("distances");
            double[][] timeMatrix = osrmMatrix.get("durations");
            result.osrmRequests++;

            List<Map<String, Object>> vehiclesData = new ArrayList<>();
            for (Vehicle vehicle : poolVehicles) {
                Map<String, Object> vehicleData = new HashMap<>();
                vehicleData.put("id", vehicle.id);
                vehicleData.put("code", vehicle.code);
                vehicleData.put("vehicle_type", vehicle.vehicleType.name());
                vehicleData.put("capacity", vehicle.capacity != null ? vehicle.capacity : 9999999);
                vehicleData.put("gross_weight", vehicle.grossWeight != null ? vehicle.grossWeight : 2000);
                vehicleData.put("average_speed", vehicle.averageSpeed != null ? vehicle.averageSpeed : 40);
                vehicleData.put("working_start", vehicle.workingStart != null ? vehicle.workingStart : 420);
                vehicleData.put("working_end", vehicle.workingEnd != null ? vehicle.workingEnd : 1260);
                vehiclesData.add(vehicleData);
            }

            List<Map<String, Object>> ordersData = new ArrayList<>();
            for (Order o : clusterOrders) {
                Map<String, Object> od = new HashMap<>();
                od.put("id", o.id);
                od.put("code", o.code);
                od.put("latitude", o.latitude);
                od.put("longitude", o.longitude);
                od.put("demand", o.demand != null ? o.demand : 1);
                od.put("service_time", o.serviceTime != null ? o.serviceTime : 10);
                od.put("window_start", o.timeWindowStart != null ? o.timeWindowStart : 0);
                od.put("window_end", o.timeWindowEnd != null ? o.timeWindowEnd : 1440);
                ordersData.add(od);
            }

            Map<String, Set<String>> forbiddenArcs = buildForbiddenArcs(
                    coordinates, clusterOrders, poolVehicles, dbRestrictions,
                    depot.workingStart != null ? depot.workingStart : 420,
                    depot.workingEnd != null ? depot.workingEnd : 1260);

            for (Set<String> arcs : forbiddenArcs.values()) {
                result.restrictionsApplied += arcs.size();
            }

            List<Map<String, Object>> solverResults = RoutingSolver.solve(
                    distanceMatrix, timeMatrix, vehiclesData, ordersData, forbiddenArcs, 0, 2);

            Set<Integer> assignedNodeIndices = new HashSet<>();

            if (solverResults != null && !solverResults.isEmpty()) {
                for (int vIdx = 0; vIdx < solverResults.size(); vIdx++) {
                    Vehicle vehicle = poolVehicles.get(vIdx);
                    Map<String, Object> bestRoute = solverResults.get(vIdx);

                    @SuppressWarnings("unchecked")
                    List<Integer> nodeList = (List<Integer>) bestRoute.get("route");
                    double routeDistance = ((Number) bestRoute.get("distance")).doubleValue();

                    List<Map<String, Object>> vehicleOrders = new ArrayList<>();
                    List<Integer> actualRoute = List.of(0, 0);
                    double weightUsed = 0.0;

                    if (nodeList.size() > 2) {
                        for (Integer index : nodeList) {
                            if (index == 0)
                                continue;
                            int orderIdx = index - 1;
                            if (orderIdx < clusterOrders.size()) {
                                assignedNodeIndices.add(index);
                                Order o = clusterOrders.get(orderIdx);
                                double oDemand = o.demand != null ? o.demand.doubleValue() : 0.0;
                                weightUsed += oDemand;

                                Map<String, Object> orderInfo = new HashMap<>();
                                orderInfo.put("order_id", o.id);
                                orderInfo.put("order_code", o.code);
                                orderInfo.put("lat", o.latitude);
                                orderInfo.put("lon", o.longitude);
                                orderInfo.put("demand", oDemand);
                                orderInfo.put("address", o.address != null ? o.address : "");
                                orderInfo.put("time_window", String.format("%02d:%02d - %02d:%02d",
                                        (o.timeWindowStart != null ? o.timeWindowStart : 0) / 60,
                                        (o.timeWindowStart != null ? o.timeWindowStart : 0) % 60,
                                        (o.timeWindowEnd != null ? o.timeWindowEnd : 1440) / 60,
                                        (o.timeWindowEnd != null ? o.timeWindowEnd : 1440) % 60));
                                vehicleOrders.add(orderInfo);
                            }
                        }
                        actualRoute = nodeList;
                    }

                    List<double[]> routeCoords = new ArrayList<>();
                    for (int nodeIdx : actualRoute)
                        routeCoords.add(coordinates.get(nodeIdx));

                    Map<String, Object> routeGeoData = actualRoute.size() > 2
                            ? osrmService.getRouteGeometry(routeCoords)
                            : new HashMap<>();
                    
                    if (!includeGeometry) {
                        routeGeoData.remove("geometry");
                    }
                            
                    if (actualRoute.size() > 2)
                        result.osrmRequests++;

                    Map<String, Object> routeResult = new HashMap<>();
                    routeResult.put("vehicle_id", vehicle.id);
                    routeResult.put("vehicle_code", vehicle.code);
                    routeResult.put("vehicle_type",
                            vehicle.vehicleType != null ? vehicle.vehicleType.name() : "UNKNOWN");
                    routeResult.put("weight_used", weightUsed);
                    routeResult.put("weight_capacity", vehicle.capacity != null ? vehicle.capacity : 999999L);
                    routeResult.put("distance", routeGeoData.getOrDefault("distance", routeDistance));
                    routeResult.put("duration", routeGeoData.getOrDefault("duration", 0.0));
                    routeResult.put("route", actualRoute);
                    routeResult.put("geometry", routeGeoData.getOrDefault("geometry", Map.of()));
                    routeResult.put("orders", vehicleOrders);
                    result.routes.add(routeResult);
                }

                for (int oIdx = 0; oIdx < clusterOrders.size(); oIdx++) {
                    int nodeId = oIdx + 1;
                    if (!assignedNodeIndices.contains(nodeId)) {
                        Order o = clusterOrders.get(oIdx);
                        Map<String, Object> unassigned = new HashMap<>();
                        unassigned.put("order_code", o.code);
                        unassigned.put("address", o.address != null ? o.address : "Hồ Chí Minh");
                        unassigned.put("demand", o.demand != null ? o.demand : 0);
                        unassigned.put("reason", "Vi phạm ràng buộc thời gian (Time Window)");
                        result.unassigned.add(unassigned);
                    }
                }
            } else {
                for (Order o : clusterOrders) {
                    Map<String, Object> unassigned = new HashMap<>();
                    unassigned.put("order_code", o.code);
                    unassigned.put("address", o.address != null ? o.address : "Hồ Chí Minh");
                    unassigned.put("demand", o.demand != null ? o.demand : 0);
                    unassigned.put("reason", "Solver không tìm được lộ trình khả thi (Vượt tải / Time Window)");
                    result.unassigned.add(unassigned);
                }
            }
        }
        return result;
    }

    // =========================================================
    // Optimize – Luồng chính
    // =========================================================
    @Transactional
    public Map<String, Object> optimize(boolean includeGeometry) {
        long startNano = System.nanoTime();

        Depot depot = depotRepository.findDefault()
                .orElseThrow(() -> new IllegalStateException("Depot not found"));

        List<Vehicle> vehicles = vehicleRepository.findAvailable();
        if (vehicles.isEmpty())
            throw new IllegalStateException("No available vehicles");

        List<Order> orders = orderRepository.findPending();
        if (orders.isEmpty())
            throw new IllegalStateException("No pending orders");

        List<RegionRestriction> dbRestrictions = restrictionRepository.findAllRestrictions();

        // Tách luồng
        List<Order> heavyOrders = new ArrayList<>();
        List<Order> lightOrders = new ArrayList<>();
        for (Order o : orders) {
            if ((o.demand != null && o.demand > 20) || (o.volume != null && o.volume > 0.4)) {
                heavyOrders.add(o);
            } else {
                lightOrders.add(o);
            }
        }

        List<Vehicle> truckVehicles = new ArrayList<>();
        List<Vehicle> lightVehicles = new ArrayList<>();
        for (Vehicle v : vehicles) {
            if ("TRUCK".equalsIgnoreCase(v.vehicleType.name())) {
                truckVehicles.add(v);
            } else {
                lightVehicles.add(v);
            }
        }

        if (!heavyOrders.isEmpty() && truckVehicles.isEmpty()) {
            lightOrders.addAll(heavyOrders);
            heavyOrders.clear();
        }
        if (!truckVehicles.isEmpty() && heavyOrders.isEmpty()) {
            lightVehicles.addAll(truckVehicles);
            truckVehicles.clear();
        }

        List<Map<String, Object>> optimizedRoutes = new ArrayList<>();
        List<Map<String, Object>> unassignedOrders = new ArrayList<>();
        int osrmRequests = 0;
        int totalRestrictionsApplied = 0;

        SubgroupResult truckResult = solveForSubgroup(depot, truckVehicles, heavyOrders, dbRestrictions, includeGeometry);
        optimizedRoutes.addAll(truckResult.routes);
        unassignedOrders.addAll(truckResult.unassigned);
        osrmRequests += truckResult.osrmRequests;
        totalRestrictionsApplied += truckResult.restrictionsApplied;

        SubgroupResult lightResult = solveForSubgroup(depot, lightVehicles, lightOrders, dbRestrictions, includeGeometry);
        optimizedRoutes.addAll(lightResult.routes);
        unassignedOrders.addAll(lightResult.unassigned);
        osrmRequests += lightResult.osrmRequests;
        totalRestrictionsApplied += lightResult.restrictionsApplied;

        double elapsedMs = (System.nanoTime() - startNano) / 1_000_000.0;
        elapsedMs = Math.round(elapsedMs * 100.0) / 100.0;

        Map<String, Object> benchmark = new HashMap<>();
        benchmark.put("framework", "Quarkus");
        benchmark.put("algorithm", "Google OR-Tools");
        benchmark.put("clustering", "Multi-Vehicle Spatiotemporal K-Means");
        benchmark.put("execution_time_ms", elapsedMs);
        benchmark.put("osrm_requests", osrmRequests);
        benchmark.put("solver_runs", vehicles.size());

        Map<String, Object> summary = new HashMap<>();
        summary.put("depot", depot.code);
        summary.put("depot_lat", depot.latitude);
        summary.put("depot_lon", depot.longitude);
        summary.put("vehicle_count", vehicles.size());
        summary.put("order_count", orders.size());
        summary.put("unassigned_count", unassignedOrders.size());
        summary.put("cluster_count", vehicles.size());
        summary.put("restriction_count", dbRestrictions.size());
        summary.put("restrictions_applied", totalRestrictionsApplied);

        Map<String, Object> response = new HashMap<>();
        response.put("benchmark", benchmark);
        response.put("summary", summary);
        response.put("routes", optimizedRoutes);
        response.put("unassigned_orders", unassignedOrders);

        return response;
    }
}
