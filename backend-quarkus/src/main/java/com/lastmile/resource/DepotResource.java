package com.lastmile.resource;

import com.lastmile.dto.ApiResponse;
import com.lastmile.dto.DepotCreateDTO;
import com.lastmile.dto.DepotUpdateDTO;
import com.lastmile.entity.Depot;
import com.lastmile.service.DepotService;
import jakarta.inject.Inject;
import jakarta.validation.Valid;
import jakarta.ws.rs.*;
import jakarta.ws.rs.core.MediaType;
import jakarta.ws.rs.core.Response;

@Path("/api/v1/depots")
@Produces(MediaType.APPLICATION_JSON)
@Consumes(MediaType.APPLICATION_JSON)
public class DepotResource {

    @Inject
    DepotService service;

    @GET
    public Response getAll() {
        return Response.ok(ApiResponse.success(service.getAll(), "Lấy danh sách kho thành công")).build();
    }

    @GET
    @Path("/{id}")
    public Response getById(@PathParam("id") Integer id) {
        Depot entity = service.getById(id);
        if (entity == null)
            return Response.status(Response.Status.NOT_FOUND)
                           .entity(ApiResponse.error("Không tìm thấy kho id=" + id)).build();
        return Response.ok(ApiResponse.success(entity, "Lấy thông tin kho thành công")).build();
    }

    @POST
    public Response create(@Valid DepotCreateDTO dto) {
        Depot created = service.create(dto);
        return Response.status(Response.Status.CREATED)
                       .entity(ApiResponse.success(created, "Tạo kho thành công")).build();
    }

    @PUT
    @Path("/{id}")
    public Response update(@PathParam("id") Integer id, @Valid DepotUpdateDTO dto) {
        Depot updated = service.update(id, dto);
        if (updated == null)
            return Response.status(Response.Status.NOT_FOUND)
                           .entity(ApiResponse.error("Không tìm thấy kho id=" + id)).build();
        return Response.ok(ApiResponse.success(updated, "Cập nhật kho thành công")).build();
    }

    @DELETE
    @Path("/{id}")
    public Response delete(@PathParam("id") Integer id) {
        if (service.delete(id))
            return Response.ok(ApiResponse.success(null, "Xóa kho thành công")).build();
        return Response.status(Response.Status.NOT_FOUND)
                       .entity(ApiResponse.error("Không tìm thấy kho id=" + id)).build();
    }
}
