package com.lastmile.resource;

import com.lastmile.dto.ApiResponse;
import com.lastmile.dto.RegionRestrictionCreateDTO;
import com.lastmile.dto.RegionRestrictionUpdateDTO;
import com.lastmile.entity.RegionRestriction;
import com.lastmile.service.RegionRestrictionService;
import jakarta.inject.Inject;
import jakarta.validation.Valid;
import jakarta.ws.rs.*;
import jakarta.ws.rs.core.MediaType;
import jakarta.ws.rs.core.Response;

@Path("/api/v1/regionrestrictions")
@Produces(MediaType.APPLICATION_JSON)
@Consumes(MediaType.APPLICATION_JSON)
public class RegionRestrictionResource {

    @Inject
    RegionRestrictionService service;

    @GET
    public Response getAll() {
        return Response.ok(ApiResponse.success(service.getAll(), "Lấy danh sách hạn chế thành công")).build();
    }

    @GET
    @Path("/{id}")
    public Response getById(@PathParam("id") Integer id) {
        RegionRestriction entity = service.getById(id);
        if (entity == null)
            return Response.status(Response.Status.NOT_FOUND)
                           .entity(ApiResponse.error("Không tìm thấy hạn chế id=" + id)).build();
        return Response.ok(ApiResponse.success(entity, "Lấy thông tin hạn chế thành công")).build();
    }

    @POST
    public Response create(@Valid RegionRestrictionCreateDTO dto) {
        RegionRestriction created = service.create(dto);
        return Response.status(Response.Status.CREATED)
                       .entity(ApiResponse.success(created, "Tạo hạn chế thành công")).build();
    }

    @PUT
    @Path("/{id}")
    public Response update(@PathParam("id") Integer id, @Valid RegionRestrictionUpdateDTO dto) {
        RegionRestriction updated = service.update(id, dto);
        if (updated == null)
            return Response.status(Response.Status.NOT_FOUND)
                           .entity(ApiResponse.error("Không tìm thấy hạn chế id=" + id)).build();
        return Response.ok(ApiResponse.success(updated, "Cập nhật hạn chế thành công")).build();
    }

    @DELETE
    @Path("/{id}")
    public Response delete(@PathParam("id") Integer id) {
        if (service.delete(id))
            return Response.ok(ApiResponse.success(null, "Xóa hạn chế thành công")).build();
        return Response.status(Response.Status.NOT_FOUND)
                       .entity(ApiResponse.error("Không tìm thấy hạn chế id=" + id)).build();
    }
}
