package com.lastmile.resource;

import com.lastmile.service.MapService;
import jakarta.inject.Inject;
import jakarta.ws.rs.*;
import jakarta.ws.rs.core.MediaType;
import jakarta.ws.rs.core.Response;
import java.util.Map;

@Path("/api/v1/map")
@Produces(MediaType.APPLICATION_JSON)
public class MapResource {

    @Inject
    MapService mapService;

    /** Kiểm tra OSRM có đang hoạt động không — mirror của GET /map/health. */
    @GET
    @Path("/health")
    public Response health() {
        boolean alive = mapService.isOsrmAlive();
        if (alive) {
            return Response.ok(Map.of("status", "ok", "osrm_alive", true)).build();
        } else {
            return Response.status(503).entity(Map.of("status", "error", "osrm_alive", false)).build();
        }
    }

    /** Snap GPS vào node OSM gần nhất — mirror của GET /map/nearest. */
    @GET
    @Path("/nearest")
    public Response nearest(
            @QueryParam("latitude") Double latitude,
            @QueryParam("longitude") Double longitude) {
        if (latitude == null || longitude == null) {
            return Response.status(400).entity(Map.of("error", "Missing latitude/longitude")).build();
        }
        String json = mapService.getNearestSnap(latitude, longitude);
        if (json != null) {
            return Response.ok(json).build();
        }
        return Response.status(502).entity(Map.of("error", "Failed to connect to OSRM")).build();
    }

    /** Lấy tuyến đường giữa 2 điểm — mirror của GET /map/route. */
    @GET
    @Path("/route")
    public Response getRoute(
            @QueryParam("start_lat") Double startLat,
            @QueryParam("start_lon") Double startLon,
            @QueryParam("end_lat") Double endLat,
            @QueryParam("end_lon") Double endLon) {
        if (startLat == null || startLon == null || endLat == null || endLon == null) {
            return Response.status(400).entity(Map.of("error", "Missing start_lat/start_lon/end_lat/end_lon")).build();
        }
        try {
            String json = mapService.getRoute(startLat, startLon, endLat, endLon);
            if (json != null) return Response.ok(json).build();
            return Response.status(502).entity(Map.of("error", "Failed to connect to OSRM")).build();
        } catch (Exception e) {
            return Response.status(500).entity(Map.of("error", e.getMessage())).build();
        }
    }

    /** Lấy khoảng cách và thời gian — mirror của GET /map/distance. */
    @GET
    @Path("/distance")
    public Response getDistance(
            @QueryParam("start_lat") Double startLat,
            @QueryParam("start_lon") Double startLon,
            @QueryParam("end_lat") Double endLat,
            @QueryParam("end_lon") Double endLon) {
        if (startLat == null || startLon == null || endLat == null || endLon == null) {
            return Response.status(400).entity(Map.of("error", "Missing start_lat/start_lon/end_lat/end_lon")).build();
        }
        try {
            String json = mapService.getDistance(startLat, startLon, endLat, endLon);
            if (json != null) return Response.ok(json).build();
            return Response.status(502).entity(Map.of("error", "Failed to connect to OSRM")).build();
        } catch (Exception e) {
            return Response.status(500).entity(Map.of("error", e.getMessage())).build();
        }
    }

    /** Lấy GeoJSON Geometry — mirror của GET /map/geometry. */
    @GET
    @Path("/geometry")
    public Response getGeometry(
            @QueryParam("start_lat") Double startLat,
            @QueryParam("start_lon") Double startLon,
            @QueryParam("end_lat") Double endLat,
            @QueryParam("end_lon") Double endLon) {
        if (startLat == null || startLon == null || endLat == null || endLon == null) {
            return Response.status(400).entity(Map.of("error", "Missing start_lat/start_lon/end_lat/end_lon")).build();
        }
        try {
            String json = mapService.getGeometry(startLat, startLon, endLat, endLon);
            if (json != null) return Response.ok(json).build();
            return Response.status(502).entity(Map.of("error", "Failed to connect to OSRM")).build();
        } catch (Exception e) {
            return Response.status(500).entity(Map.of("error", e.getMessage())).build();
        }
    }
}
