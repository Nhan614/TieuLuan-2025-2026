package com.lastmile.service;

import com.lastmile.entity.Depot;
import com.lastmile.entity.Order;
import com.lastmile.entity.Vehicle;
import com.lastmile.repository.DepotRepository;
import com.lastmile.repository.OrderRepository;
import com.lastmile.repository.VehicleRepository;
import com.lastmile.solver.RoutingSolver;
import jakarta.enterprise.context.ApplicationScoped;
import jakarta.inject.Inject;
import jakarta.transaction.Transactional;

import java.util.ArrayList;
import java.util.Collections;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Random;

/**
 * Dịch vụ tối ưu hóa tuyến giao hàng – mirror của routing_service.py.
 *
 * <p>Luồng xử lý:
 * <ol>
 *   <li>Load Depot, Vehicles, Orders từ DB</li>
 *   <li>K-Means clustering (k = số xe, seed = 42)</li>
 *   <li>Với mỗi cụm: OSRM Table API → OR-Tools VRP → OSRM Route API</li>
 *   <li>Trả về JSON response</li>
 * </ol>
 */
@ApplicationScoped
public class RoutingService {

    private static final int KMEANS_MAX_ITERS = 20;
    private static final long KMEANS_SEED = 42L;

    @Inject
    DepotRepository depotRepository;

    @Inject
    VehicleRepository vehicleRepository;

    @Inject
    OrderRepository orderRepository;

    @Inject
    OsrmService osrmService;

    // =========================================================
    // K-Means Clustering – mirror chính xác Python logic
    // =========================================================

    /**
     * Thuật toán K-Means thuần phân cụm đơn hàng theo vùng địa lý.
     *
     * <p>Mirror của {@code _kmeans_clustering} trong routing_service.py:
     * <ul>
     *   <li>Random seed cố định: 42 (giống Python random.seed(42))</li>
     *   <li>Khoảng cách Euclidean bình phương: (lat1-lat2)^2 + (lon1-lon2)^2</li>
     *   <li>Tối đa KMEANS_MAX_ITERS = 20 vòng lặp</li>
     * </ul>
     *
     * @param points Danh sách điểm [{lat, lon, order}]
     * @param k      Số cụm (bằng số xe)
     * @return Danh sách k cụm, mỗi cụm là list điểm
     */
    @SuppressWarnings("unchecked")
    static List<List<Map<String, Object>>> kMeansClustering(
            List<Map<String, Object>> points, int k) {

        if (points == null || points.isEmpty() || k <= 0) {
            return List.of();
        }

        // Edge case: ít điểm hơn số cụm → mỗi điểm là một cụm
        if (points.size() <= k) {
            List<List<Map<String, Object>>> result = new ArrayList<>();
            for (Map<String, Object> p : points) {
                List<Map<String, Object>> cluster = new ArrayList<>();
                cluster.add(p);
                result.add(cluster);
            }
            // Thêm cụm rỗng nếu cần
            while (result.size() < k) {
                result.add(new ArrayList<>());
            }
            return result;
        }

        // Khởi tạo ngẫu nhiên k tâm cụm với seed cố định 42
        List<Map<String, Object>> shuffled = new ArrayList<>(points);
        Collections.shuffle(shuffled, new Random(KMEANS_SEED));
        List<double[]> centroidsCoords = new ArrayList<>();
        for (int i = 0; i < k; i++) {
            Map<String, Object> c = shuffled.get(i);
            centroidsCoords.add(new double[]{
                    ((Number) c.get("lat")).doubleValue(),
                    ((Number) c.get("lon")).doubleValue()
            });
        }

        List<List<Map<String, Object>>> clusters = new ArrayList<>();

        for (int iter = 0; iter < KMEANS_MAX_ITERS; iter++) {
            // Khởi tạo k cụm rỗng
            clusters = new ArrayList<>();
            for (int i = 0; i < k; i++) {
                clusters.add(new ArrayList<>());
            }

            // Gán mỗi điểm vào tâm cụm gần nhất
            for (Map<String, Object> p : points) {
                double pLat = ((Number) p.get("lat")).doubleValue();
                double pLon = ((Number) p.get("lon")).doubleValue();

                double minDist = Double.MAX_VALUE;
                int bestIdx = 0;

                for (int i = 0; i < k; i++) {
                    double cLat = centroidsCoords.get(i)[0];
                    double cLon = centroidsCoords.get(i)[1];
                    double dist = (pLat - cLat) * (pLat - cLat) + (pLon - cLon) * (pLon - cLon);
                    if (dist < minDist) {
                        minDist = dist;
                        bestIdx = i;
                    }
                }
                clusters.get(bestIdx).add(p);
            }

            // Cập nhật tâm cụm mới
            List<double[]> newCentroidsCoords = new ArrayList<>();
            boolean converged = true;

            for (int i = 0; i < k; i++) {
                List<Map<String, Object>> clusterPoints = clusters.get(i);
                if (clusterPoints.isEmpty()) {
                    newCentroidsCoords.add(centroidsCoords.get(i));
                    continue;
                }

                double avgLat = 0, avgLon = 0;
                for (Map<String, Object> p : clusterPoints) {
                    avgLat += ((Number) p.get("lat")).doubleValue();
                    avgLon += ((Number) p.get("lon")).doubleValue();
                }
                avgLat /= clusterPoints.size();
                avgLon /= clusterPoints.size();

                double[] oldCentroid = centroidsCoords.get(i);
                if (Math.abs(oldCentroid[0] - avgLat) > 1e-10 ||
                        Math.abs(oldCentroid[1] - avgLon) > 1e-10) {
                    converged = false;
                }
                newCentroidsCoords.add(new double[]{avgLat, avgLon});
            }

            centroidsCoords = newCentroidsCoords;
            if (converged) break;
        }

        return clusters;
    }

    // =========================================================
    // Optimize – Luồng chính
    // =========================================================

    @Transactional
    public Map<String, Object> optimize() {
        long startNano = System.nanoTime();

        // --------------------------------------------------
        // 1. Load data từ DB
        // --------------------------------------------------
        Depot depot = depotRepository.findDefault()
                .orElseThrow(() -> new IllegalStateException("Depot not found"));

        List<Vehicle> vehicles = vehicleRepository.findAvailable();
        if (vehicles.isEmpty()) {
            throw new IllegalStateException("No available vehicles");
        }

        List<Order> orders = orderRepository.findPending();
        if (orders.isEmpty()) {
            throw new IllegalStateException("No pending orders");
        }

        int numVehicles = vehicles.size();

        // --------------------------------------------------
        // 2. K-Means clustering (k = số xe)
        // --------------------------------------------------
        List<Map<String, Object>> pointsToCluster = new ArrayList<>();
        for (Order o : orders) {
            Map<String, Object> point = new HashMap<>();
            point.put("lat", o.latitude);
            point.put("lon", o.longitude);
            point.put("order", o);
            pointsToCluster.add(point);
        }

        List<List<Map<String, Object>>> clusteredData = kMeansClustering(pointsToCluster, numVehicles);

        // --------------------------------------------------
        // 3. Tối ưu từng cụm độc lập
        // --------------------------------------------------
        List<Map<String, Object>> optimizedRoutes = new ArrayList<>();
        int osrmRequests = 0;

        for (int vehicleIdx = 0; vehicleIdx < numVehicles; vehicleIdx++) {
            Vehicle vehicle = vehicles.get(vehicleIdx);
            List<Map<String, Object>> cluster = vehicleIdx < clusteredData.size()
                    ? clusteredData.get(vehicleIdx)
                    : List.of();

            if (cluster.isEmpty()) {
                Map<String, Object> emptyRoute = new HashMap<>();
                emptyRoute.put("vehicle_id", vehicle.id);
                emptyRoute.put("vehicle_code", vehicle.code);
                emptyRoute.put("distance", 0.0);
                emptyRoute.put("duration", 0.0);
                emptyRoute.put("route", List.of(0, 0));
                emptyRoute.put("geometry", Map.of());
                emptyRoute.put("orders", List.of());
                optimizedRoutes.add(emptyRoute);
                continue;
            }

            // Tập hợp đơn hàng của cụm
            List<Order> clusterOrders = new ArrayList<>();
            for (Map<String, Object> p : cluster) {
                clusterOrders.add((Order) p.get("order"));
            }

            // Build coordinates – Depot ở index 0
            List<double[]> coordinates = new ArrayList<>();
            coordinates.add(new double[]{depot.latitude, depot.longitude});
            for (Order o : clusterOrders) {
                coordinates.add(new double[]{o.latitude, o.longitude});
            }

            // Gọi OSRM Table API
            double[][] distanceMatrix = osrmService.getDistanceMatrix(coordinates);
            osrmRequests++;

            // Chuẩn bị dữ liệu cho OR-Tools
            List<Map<String, Object>> vehiclesData = new ArrayList<>();
            Map<String, Object> vehicleData = new HashMap<>();
            vehicleData.put("id", vehicle.id);
            vehicleData.put("code", vehicle.code);
            vehicleData.put("capacity", 9999999);
            vehicleData.put("gross_weight", vehicle.grossWeight != null ? vehicle.grossWeight : 2000);
            vehicleData.put("average_speed", vehicle.averageSpeed != null ? vehicle.averageSpeed : 40);
            vehicleData.put("working_start", vehicle.workingStart != null ? vehicle.workingStart : 480);
            vehicleData.put("working_end", vehicle.workingEnd != null ? vehicle.workingEnd : 1080);
            vehiclesData.add(vehicleData);

            List<Map<String, Object>> ordersData = new ArrayList<>();
            for (Order o : clusterOrders) {
                Map<String, Object> od = new HashMap<>();
                od.put("id", o.id);
                od.put("code", o.code);
                od.put("latitude", o.latitude);
                od.put("longitude", o.longitude);
                od.put("demand", o.demand != null ? o.demand : 1);
                od.put("window_start", o.timeWindowStart != null ? o.timeWindowStart : 0);
                od.put("window_end", o.timeWindowEnd != null ? o.timeWindowEnd : 1440);
                ordersData.add(od);
            }

            // Chạy OR-Tools VRP
            List<Map<String, Object>> solverResults = RoutingSolver.solve(
                    distanceMatrix,
                    vehiclesData,
                    ordersData,
                    0,  // depot index
                    2   // time limit seconds
            );

            List<Map<String, Object>> vehicleOrders = new ArrayList<>();
            List<Integer> actualRoute = List.of(0, 0);
            double routeDistance = 0;

            if (!solverResults.isEmpty()) {
                @SuppressWarnings("unchecked")
                Map<String, Object> bestRoute = solverResults.get(0);
                @SuppressWarnings("unchecked")
                List<Integer> nodeList = (List<Integer>) bestRoute.get("route");
                routeDistance = ((Number) bestRoute.get("distance")).doubleValue();
                actualRoute = nodeList;

                for (Integer index : nodeList) {
                    if (index == 0) continue;
                    int orderIdx = index - 1;
                    if (orderIdx < clusterOrders.size()) {
                        Order o = clusterOrders.get(orderIdx);
                        Map<String, Object> orderInfo = new HashMap<>();
                        orderInfo.put("order_id", o.id);
                        orderInfo.put("order_code", o.code);
                        orderInfo.put("lat", o.latitude);
                        orderInfo.put("lon", o.longitude);
                        vehicleOrders.add(orderInfo);
                    }
                }
            }

            // Chuyển route node indexes thành tọa độ thực
            List<double[]> routeCoords = new ArrayList<>();
            for (int nodeIdx : actualRoute) {
                routeCoords.add(coordinates.get(nodeIdx));
            }

            // Gọi OSRM Route API để lấy geometry
            Map<String, Object> routeGeoData = osrmService.getRouteGeometry(routeCoords);
            osrmRequests++;

            Map<String, Object> routeResult = new HashMap<>();
            routeResult.put("vehicle_id", vehicle.id);
            routeResult.put("vehicle_code", vehicle.code);
            routeResult.put("distance", routeGeoData.getOrDefault("distance", routeDistance));
            routeResult.put("duration", routeGeoData.getOrDefault("duration", 0.0));
            routeResult.put("route", actualRoute);
            routeResult.put("geometry", routeGeoData.getOrDefault("geometry", Map.of()));
            routeResult.put("orders", vehicleOrders);
            optimizedRoutes.add(routeResult);
        }

        // --------------------------------------------------
        // Trả về kết quả benchmark
        // --------------------------------------------------
        double elapsedMs = (System.nanoTime() - startNano) / 1_000_000.0;
        elapsedMs = Math.round(elapsedMs * 100.0) / 100.0;

        Map<String, Object> benchmark = new HashMap<>();
        benchmark.put("framework", "Quarkus");
        benchmark.put("algorithm", "Google OR-Tools");
        benchmark.put("clustering", "K-Means");
        benchmark.put("execution_time_ms", elapsedMs);
        benchmark.put("osrm_requests", osrmRequests);
        benchmark.put("solver_runs", clusteredData.size());

        Map<String, Object> summary = new HashMap<>();
        summary.put("depot", depot.code);
        summary.put("depot_lat", depot.latitude);
        summary.put("depot_lon", depot.longitude);
        summary.put("vehicle_count", vehicles.size());
        summary.put("order_count", orders.size());
        summary.put("cluster_count", clusteredData.size());
        summary.put("solver_runs", clusteredData.size());

        Map<String, Object> response = new HashMap<>();
        response.put("benchmark", benchmark);
        response.put("summary", summary);
        response.put("routes", optimizedRoutes);

        return response;
    }
}
