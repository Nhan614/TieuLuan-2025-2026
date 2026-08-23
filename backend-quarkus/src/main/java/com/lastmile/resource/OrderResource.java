package com.lastmile.resource;

import com.lastmile.dto.ApiResponse;
import com.lastmile.dto.OrderCreateDTO;
import com.lastmile.dto.OrderUpdateDTO;
import com.lastmile.entity.Order;
import com.lastmile.service.OrderService;
import jakarta.inject.Inject;
import jakarta.validation.Valid;
import jakarta.ws.rs.*;
import jakarta.ws.rs.core.MediaType;
import jakarta.ws.rs.core.Response;

@Path("/api/v1/orders")
@Produces(MediaType.APPLICATION_JSON)
@Consumes(MediaType.APPLICATION_JSON)
public class OrderResource {

    @Inject
    OrderService service;

    @GET
    public Response getAll() {
        return Response.ok(ApiResponse.success(service.getAll(), "Lấy danh sách đơn hàng thành công")).build();
    }

    @GET
    @Path("/pending")
    public Response getPending() {
        return Response.ok(ApiResponse.success(service.getPendingOrders(), "Lấy đơn hàng chờ xử lý thành công")).build();
    }

    @GET
    @Path("/{id}")
    public Response getById(@PathParam("id") Integer id) {
        Order entity = service.getById(id);
        if (entity == null)
            return Response.status(Response.Status.NOT_FOUND)
                           .entity(ApiResponse.error("Không tìm thấy đơn hàng id=" + id)).build();
        return Response.ok(ApiResponse.success(entity, "Lấy thông tin đơn hàng thành công")).build();
    }

    @POST
    public Response create(@Valid OrderCreateDTO dto) {
        Order created = service.create(dto);
        return Response.status(Response.Status.CREATED)
                       .entity(ApiResponse.success(created, "Tạo đơn hàng thành công")).build();
    }

    @PUT
    @Path("/{id}")
    public Response update(@PathParam("id") Integer id, @Valid OrderUpdateDTO dto) {
        Order updated = service.update(id, dto);
        if (updated == null)
            return Response.status(Response.Status.NOT_FOUND)
                           .entity(ApiResponse.error("Không tìm thấy đơn hàng id=" + id)).build();
        return Response.ok(ApiResponse.success(updated, "Cập nhật đơn hàng thành công")).build();
    }

    @DELETE
    @Path("/{id}")
    public Response delete(@PathParam("id") Integer id) {
        if (service.delete(id))
            return Response.ok(ApiResponse.success(null, "Xóa đơn hàng thành công")).build();
        return Response.status(Response.Status.NOT_FOUND)
                       .entity(ApiResponse.error("Không tìm thấy đơn hàng id=" + id)).build();
    }
}
