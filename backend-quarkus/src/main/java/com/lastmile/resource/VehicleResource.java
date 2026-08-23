package com.lastmile.resource;

import com.lastmile.dto.ApiResponse;
import com.lastmile.dto.VehicleCreateDTO;
import com.lastmile.dto.VehicleUpdateDTO;
import com.lastmile.entity.Vehicle;
import com.lastmile.service.VehicleService;
import jakarta.inject.Inject;
import jakarta.validation.Valid;
import jakarta.ws.rs.*;
import jakarta.ws.rs.core.MediaType;
import jakarta.ws.rs.core.Response;

@Path("/api/v1/vehicles")
@Produces(MediaType.APPLICATION_JSON)
@Consumes(MediaType.APPLICATION_JSON)
public class VehicleResource {

    @Inject
    VehicleService service;

    @GET
    public Response getAll() {
        return Response.ok(ApiResponse.success(service.getAll(), "Lấy danh sách phương tiện thành công")).build();
    }

    @GET
    @Path("/{id}")
    public Response getById(@PathParam("id") Integer id) {
        Vehicle entity = service.getById(id);
        if (entity == null)
            return Response.status(Response.Status.NOT_FOUND)
                           .entity(ApiResponse.error("Không tìm thấy phương tiện id=" + id)).build();
        return Response.ok(ApiResponse.success(entity, "Lấy thông tin phương tiện thành công")).build();
    }

    @POST
    public Response create(@Valid VehicleCreateDTO dto) {
        Vehicle created = service.create(dto);
        return Response.status(Response.Status.CREATED)
                       .entity(ApiResponse.success(created, "Tạo phương tiện thành công")).build();
    }

    @PUT
    @Path("/{id}")
    public Response update(@PathParam("id") Integer id, @Valid VehicleUpdateDTO dto) {
        Vehicle updated = service.update(id, dto);
        if (updated == null)
            return Response.status(Response.Status.NOT_FOUND)
                           .entity(ApiResponse.error("Không tìm thấy phương tiện id=" + id)).build();
        return Response.ok(ApiResponse.success(updated, "Cập nhật phương tiện thành công")).build();
    }

    @DELETE
    @Path("/{id}")
    public Response delete(@PathParam("id") Integer id) {
        if (service.delete(id))
            return Response.ok(ApiResponse.success(null, "Xóa phương tiện thành công")).build();
        return Response.status(Response.Status.NOT_FOUND)
                       .entity(ApiResponse.error("Không tìm thấy phương tiện id=" + id)).build();
    }
}
