package com.lastmile.service;

import jakarta.enterprise.context.ApplicationScoped;
import org.eclipse.microprofile.config.inject.ConfigProperty;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;

@ApplicationScoped
public class MapService {

    @ConfigProperty(name = "osrm.base-url", defaultValue = "http://localhost:5000")
    String osrmBaseUrl;

    private final HttpClient httpClient = HttpClient.newBuilder()
            .connectTimeout(Duration.ofSeconds(2))
            .build();

    public boolean isOsrmAlive() {
        try {
            HttpRequest request = HttpRequest.newBuilder()
                    .uri(URI.create(osrmBaseUrl + "/nearest/v1/driving/106.6297,10.8231"))
                    .GET()
                    .build();
            HttpResponse<String> response = httpClient.send(request, HttpResponse.BodyHandlers.ofString());
            return response.statusCode() == 200;
        } catch (Exception e) {
            return false;
        }
    }

    /** Snap GPS vào node OSM gần nhất — mirror của OSRMService.get_nearest(). */
    public String getNearestSnap(double latitude, double longitude) {
        try {
            HttpRequest request = HttpRequest.newBuilder()
                    .uri(URI.create(osrmBaseUrl + "/nearest/v1/driving/" + longitude + "," + latitude))
                    .GET()
                    .build();
            HttpResponse<String> response = httpClient.send(request, HttpResponse.BodyHandlers.ofString());
            if (response.statusCode() == 200) {
                return response.body();
            }
        } catch (Exception e) {
            // ignore
        }
        return null;
    }

    /** Lấy tuyến đường giữa 2 điểm — mirror của OSRMService.get_route(). */
    public String getRoute(double startLat, double startLon, double endLat, double endLon) {
        try {
            String url = osrmBaseUrl + "/route/v1/driving/"
                    + startLon + "," + startLat + ";"
                    + endLon + "," + endLat
                    + "?overview=full&geometries=geojson&steps=true";
            HttpRequest request = HttpRequest.newBuilder()
                    .uri(URI.create(url))
                    .timeout(java.time.Duration.ofSeconds(30))
                    .GET()
                    .build();
            HttpResponse<String> response = httpClient.send(request, HttpResponse.BodyHandlers.ofString());
            if (response.statusCode() == 200) return response.body();
        } catch (Exception e) {
            // ignore
        }
        return null;
    }

    /** Lấy khoảng cách và thời gian — mirror của OSRMService.get_distance_duration(). */
    public String getDistance(double startLat, double startLon, double endLat, double endLon) {
        return getRoute(startLat, startLon, endLat, endLon);
    }

    /** Lấy GeoJSON Geometry — mirror của OSRMService.get_geometry(). */
    public String getGeometry(double startLat, double startLon, double endLat, double endLon) {
        return getRoute(startLat, startLon, endLat, endLon);
    }
}
