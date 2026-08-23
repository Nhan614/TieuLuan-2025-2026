package com.lastmile.resource;

import com.lastmile.service.RoutingService;
import jakarta.inject.Inject;
import jakarta.ws.rs.Consumes;
import jakarta.ws.rs.POST;
import jakarta.ws.rs.Path;
import jakarta.ws.rs.Produces;
import jakarta.ws.rs.core.MediaType;
import jakarta.ws.rs.core.Response;
import jakarta.ws.rs.WebApplicationException;

import com.lastmile.dto.ApiResponse;

import jakarta.ws.rs.QueryParam;
import jakarta.ws.rs.DefaultValue;
import java.util.Map;

/**
 *
 * <p>
 * Endpoint: {@code POST /api/v1/routing/optimize}
 *
 * <p>
 * Response cùng cấu trúc JSON với FastAPI để Frontend có thể
 * gọi thay thế cho nhau khi benchmark.
 */
@Path("/api/v1/routing")
@Produces(MediaType.APPLICATION_JSON)
@Consumes(MediaType.APPLICATION_JSON)
public class RoutingResource {

    @Inject
    RoutingService routingService;

    /**
     * Tối ưu tuyến giao hàng bằng Google OR-Tools.
     */
    @POST
    @Path("/optimize")
    public ApiResponse<Object> optimize(@QueryParam("include_geometry") @DefaultValue("true") boolean includeGeometry) {
        try {
            Map<String, Object> result = routingService.optimize(includeGeometry);
            return ApiResponse.success(result, "Tối ưu tuyến giao hàng thành công");

        } catch (IllegalStateException e) {
            throw new WebApplicationException(
                    Response.status(Response.Status.BAD_REQUEST)
                            .entity(ApiResponse.error(e.getMessage()))
                            .build());

        } catch (Exception e) {
            e.printStackTrace();
            throw new WebApplicationException(
                    Response.status(Response.Status.INTERNAL_SERVER_ERROR)
                            .entity(ApiResponse.error(e.getMessage()))
                            .build());
        }
    }
}
