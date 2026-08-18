package com.lastmile.service;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.lastmile.entity.RegionRestriction;

import java.util.ArrayList;
import java.util.List;

/**
 * CÃƒÂ¡c hÃƒÂ m tiÃ¡Â»â€¡n ÃƒÂ­ch kiÃ¡Â»Æ’m tra rÃƒÂ ng buÃ¡Â»â„¢c Ã„â€˜Ã†Â°Ã¡Â»Âng cÃ¡ÂºÂ¥m (RegionRestriction)
 */
public class RestrictionUtils {

    private static final ObjectMapper mapper = new ObjectMapper();

    // =========================================================
    // 1. Line-segment Intersection (Cross-product)
    // =========================================================

    private static double crossProduct(double[] o, double[] a, double[] b) {
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
    }

    private static boolean onSegment(double[] p, double[] q, double[] r) {
        return Math.min(p[0], q[0]) <= r[0] && r[0] <= Math.max(p[0], q[0]) &&
               Math.min(p[1], q[1]) <= r[1] && r[1] <= Math.max(p[1], q[1]);
    }

    public static boolean segmentsIntersect(double[] p1, double[] p2, double[] p3, double[] p4) {
        double d1 = crossProduct(p3, p4, p1);
        double d2 = crossProduct(p3, p4, p2);
        double d3 = crossProduct(p1, p2, p3);
        double d4 = crossProduct(p1, p2, p4);

        if (((d1 > 0 && d2 < 0) || (d1 < 0 && d2 > 0)) &&
            ((d3 > 0 && d4 < 0) || (d3 < 0 && d4 > 0))) {
            return true;
        }

        if (d1 == 0 && onSegment(p3, p4, p1)) return true;
        if (d2 == 0 && onSegment(p3, p4, p2)) return true;
        if (d3 == 0 && onSegment(p1, p2, p3)) return true;
        if (d4 == 0 && onSegment(p1, p2, p4)) return true;

        return false;
    }

    // =========================================================
    // 2. KiÃ¡Â»Æ’m tra Arc cÃ¡ÂºÂ¯t Restriction LineString
    // =========================================================

    private static final java.util.concurrent.ConcurrentHashMap<String, List<double[]>> geometryCache = new java.util.concurrent.ConcurrentHashMap<>();

    private static List<double[]> parseLinestringCoords(String geometryStr) {
        if (geometryCache.containsKey(geometryStr)) {
            return geometryCache.get(geometryStr);
        }

        try {
            JsonNode geo = mapper.readTree(geometryStr);

            if (geo.has("type") && "Feature".equals(geo.get("type").asText())) {
                geo = geo.get("geometry");
            }

            if (geo == null || !geo.has("type") || !"LineString".equals(geo.get("type").asText())) {
                return null;
            }

            JsonNode coordsNode = geo.get("coordinates");
            if (coordsNode == null || coordsNode.size() < 2) {
                return null;
            }

            List<double[]> coords = new ArrayList<>();
            for (JsonNode c : coordsNode) {
                // GeoJSON lÃ†Â°u [lon, lat] -> Ã„â€˜Ã¡Â»â€¢i thÃƒÂ nh [lat, lon]
                coords.add(new double[]{c.get(1).asDouble(), c.get(0).asDouble()});
            }
            
            geometryCache.put(geometryStr, coords);
            return coords;

        } catch (Exception e) {
            return null;
        }
    }

    public static boolean arcCrossesRestriction(double[] fromCoord, double[] toCoord, RegionRestriction restriction) {
        if (restriction.geometry == null) return false;

        List<double[]> roadCoords = parseLinestringCoords(restriction.geometry);
        if (roadCoords == null) return false;

        for (int i = 0; i < roadCoords.size() - 1; i++) {
            double[] segStart = roadCoords.get(i);
            double[] segEnd = roadCoords.get(i + 1);
            if (segmentsIntersect(fromCoord, toCoord, segStart, segEnd)) {
                return true;
            }
        }
        return false;
    }

    // =========================================================
    // 3. KiÃ¡Â»Æ’m tra xe cÃƒÂ³ bÃ¡Â»â€¹ cÃ¡ÂºÂ¥m bÃ¡Â»Å¸i restriction
    // =========================================================

    public static boolean vehicleMatchesRestriction(String vehicleType, int grossWeight, RegionRestriction restriction) {
        String resType = restriction.vehicleType.name();
        return vehicleType.equalsIgnoreCase(resType) && grossWeight > restriction.maxGrossWeight;
    }

    // =========================================================
    // 4. KiÃ¡Â»Æ’m tra overlap khung giÃ¡Â»Â
    // =========================================================

    public static boolean timeWindowsOverlap(int twStart, int twEnd, int resStart, int resEnd) {
        return twStart < resEnd && twEnd > resStart;
    }
}
