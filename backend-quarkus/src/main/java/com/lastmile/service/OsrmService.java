package com.lastmile.service;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import jakarta.enterprise.context.ApplicationScoped;
import org.eclipse.microprofile.config.inject.ConfigProperty;

import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * Service giao tiếp với OSRM – mirror của osrm_service.py.
 *
 * <p>Cung cấp 2 phương thức chính:
 * <ul>
 *   <li>{@link #getDistanceMatrix} – gọi Table API để tạo ma trận khoảng cách cho OR-Tools.</li>
 *   <li>{@link #getRouteGeometry} – gọi Route API để lấy LineString vẽ bản đồ.</li>
 * </ul>
 */
@ApplicationScoped
public class OsrmService {

    @ConfigProperty(name = "osrm.base-url", defaultValue = "http://localhost:5000")
    String baseUrl;

    private final HttpClient httpClient = HttpClient.newBuilder()
            .connectTimeout(Duration.ofSeconds(10))
            .build();

    private final ObjectMapper objectMapper = new ObjectMapper();

    // =========================================================
    // Table API – Distance Matrix
    // =========================================================

    /**
     * Gọi OSRM Table API và trả về ma trận khoảng cách và thời gian.
     *
     * @param coordinates danh sách [lat, lon] – Depot ở index 0
     * @return Map chứa ma trận distances và durations tính bằng mét và giây
     */
    public Map<String, double[][]> getDistanceMatrix(List<double[]> coordinates) {
        String locationStr = buildLocationString(coordinates);
        String url = baseUrl + "/table/v1/driving/" + locationStr + "?annotations=distance,duration";

        System.out.println("================================");
        System.out.println("OSRM URL:");
        System.out.println(url);

        try {
            HttpRequest request = HttpRequest.newBuilder()
                    .uri(URI.create(url))
                    .timeout(Duration.ofSeconds(30))
                    .GET()
                    .build();

            HttpResponse<String> response = httpClient.send(request, HttpResponse.BodyHandlers.ofString());
            System.out.println("Status: " + response.statusCode());
            System.out.println("================================");

            JsonNode root = objectMapper.readTree(response.body());
            JsonNode distancesNode = root.get("distances");
            JsonNode durationsNode = root.get("durations");

            int n = distancesNode.size();
            double[][] distanceMatrix = new double[n][n];
            double[][] durationMatrix = new double[n][n];
            
            for (int i = 0; i < n; i++) {
                for (int j = 0; j < n; j++) {
                    distanceMatrix[i][j] = distancesNode.get(i).get(j).asDouble();
                    if (durationsNode != null && durationsNode.has(i) && durationsNode.get(i).has(j)) {
                        durationMatrix[i][j] = durationsNode.get(i).get(j).asDouble();
                    }
                }
            }
            
            Map<String, double[][]> result = new HashMap<>();
            result.put("distances", distanceMatrix);
            result.put("durations", durationMatrix);
            return result;

        } catch (Exception e) {
            System.err.println("OSRM Table API error: " + e.getMessage());
            throw new RuntimeException("OSRM Table API failed: " + e.getMessage(), e);
        }
    }

    // =========================================================
    // Route API – Geometry (LineString)
    // =========================================================

    /**
     * Gọi OSRM Route API để lấy geometry đường đi thực tế.
     *
     * @param coordinates danh sách [lat, lon] theo thứ tự tuyến đường
     * @return Map chứa: distance, duration, geometry (GeoJSON LineString)
     */
    public Map<String, Object> getRouteGeometry(List<double[]> coordinates) {
        if (coordinates.size() < 2) {
            return Map.of();
        }

        String locationStr = buildLocationString(coordinates);
        String url = baseUrl + "/route/v1/driving/" + locationStr
                + "?overview=full&geometries=geojson&steps=true";

        try {
            HttpRequest request = HttpRequest.newBuilder()
                    .uri(URI.create(url))
                    .timeout(Duration.ofSeconds(30))
                    .GET()
                    .build();

            HttpResponse<String> response = httpClient.send(request, HttpResponse.BodyHandlers.ofString());

            JsonNode root = objectMapper.readTree(response.body());
            JsonNode routesNode = root.get("routes");

            if (routesNode == null || routesNode.isEmpty()) {
                return Map.of();
            }

            JsonNode route = routesNode.get(0);

            Map<String, Object> result = new HashMap<>();
            result.put("distance", route.get("distance").asDouble());
            result.put("duration", route.get("duration").asDouble());
            result.put("geometry", objectMapper.convertValue(route.get("geometry"), Map.class));

            // Collect legs
            List<Object> legs = new ArrayList<>();
            if (route.has("legs")) {
                route.get("legs").forEach(leg -> legs.add(objectMapper.convertValue(leg, Map.class)));
            }
            result.put("legs", legs);

            return result;

        } catch (Exception e) {
            System.err.println("OSRM Route API error: " + e.getMessage());
            throw new RuntimeException("OSRM Route API failed: " + e.getMessage(), e);
        }
    }

    // =========================================================
    // Helper
    // =========================================================

    /**
     * Chuyển list [lat, lon] thành chuỗi "lon,lat;lon,lat;..."
     * như OSRM yêu cầu (lon trước, lat sau).
     */
    private String buildLocationString(List<double[]> coordinates) {
        StringBuilder sb = new StringBuilder();
        for (int i = 0; i < coordinates.size(); i++) {
            double lat = coordinates.get(i)[0];
            double lon = coordinates.get(i)[1];
            if (i > 0) sb.append(";");
            sb.append(lon).append(",").append(lat);
        }
        return sb.toString();
    }
}
