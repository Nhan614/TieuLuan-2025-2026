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
 * Service giao tiÃ¡ÂºÂ¿p vÃ¡Â»â€ºi OSRM Ã¢â‚¬â€œ mirror cÃ¡Â»Â§a osrm_service.py.
 *
 * <p>Cung cÃ¡ÂºÂ¥p 2 phÃ†Â°Ã†Â¡ng thÃ¡Â»Â©c chÃƒÂ­nh:
 * <ul>
 *   <li>{@link #getDistanceMatrix} Ã¢â‚¬â€œ gÃ¡Â»Âi Table API Ã„â€˜Ã¡Â»Æ’ tÃ¡ÂºÂ¡o ma trÃ¡ÂºÂ­n khoÃ¡ÂºÂ£ng cÃƒÂ¡ch cho OR-Tools.</li>
 *   <li>{@link #getRouteGeometry} Ã¢â‚¬â€œ gÃ¡Â»Âi Route API Ã„â€˜Ã¡Â»Æ’ lÃ¡ÂºÂ¥y LineString vÃ¡ÂºÂ½ bÃ¡ÂºÂ£n Ã„â€˜Ã¡Â»â€œ.</li>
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
    // Table API Ã¢â‚¬â€œ Distance Matrix
    // =========================================================

    /**
     * GÃ¡Â»Âi OSRM Table API vÃƒÂ  trÃ¡ÂºÂ£ vÃ¡Â»Â ma trÃ¡ÂºÂ­n khoÃ¡ÂºÂ£ng cÃƒÂ¡ch vÃƒÂ  thÃ¡Â»Âi gian.
     *
     * @param coordinates danh sÃƒÂ¡ch [lat, lon] Ã¢â‚¬â€œ Depot Ã¡Â»Å¸ index 0
     * @return Map chÃ¡Â»Â©a ma trÃ¡ÂºÂ­n distances vÃƒÂ  durations tÃƒÂ­nh bÃ¡ÂºÂ±ng mÃƒÂ©t vÃƒÂ  giÃƒÂ¢y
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
    // Route API Ã¢â‚¬â€œ Geometry (LineString)
    // =========================================================

    /**
     * GÃ¡Â»Âi OSRM Route API Ã„â€˜Ã¡Â»Æ’ lÃ¡ÂºÂ¥y geometry Ã„â€˜Ã†Â°Ã¡Â»Âng Ã„â€˜i thÃ¡Â»Â±c tÃ¡ÂºÂ¿.
     *
     * @param coordinates danh sÃƒÂ¡ch [lat, lon] theo thÃ¡Â»Â© tÃ¡Â»Â± tuyÃ¡ÂºÂ¿n Ã„â€˜Ã†Â°Ã¡Â»Âng
     * @return Map chÃ¡Â»Â©a: distance, duration, geometry (GeoJSON LineString)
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
     * ChuyÃ¡Â»Æ’n list [lat, lon] thÃƒÂ nh chuÃ¡Â»â€”i "lon,lat;lon,lat;..."
     * nhÃ†Â° OSRM yÃƒÂªu cÃ¡ÂºÂ§u (lon trÃ†Â°Ã¡Â»â€ºc, lat sau).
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
