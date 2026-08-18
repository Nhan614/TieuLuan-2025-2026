package com.lastmile.resource;

import com.lastmile.entity.RegionRestriction;
import com.lastmile.service.RegionRestrictionService;
import jakarta.inject.Inject;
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
        return Response.ok(service.getAll()).build();
    }

    @GET
    @Path("/{id}")
    public Response getById(@PathParam("id") Integer id) {
        RegionRestriction entity = service.getById(id);
        if (entity == null) return Response.status(Response.Status.NOT_FOUND).build();
        return Response.ok(entity).build();
    }

    @POST
    public Response create(RegionRestriction entity) {
        return Response.status(Response.Status.CREATED).entity(service.create(entity)).build();
    }

    @PUT
    @Path("/{id}")
    public Response update(@PathParam("id") Integer id, RegionRestriction entity) {
        RegionRestriction updated = service.update(id, entity);
        if (updated == null) return Response.status(Response.Status.NOT_FOUND).build();
        return Response.ok(updated).build();
    }

    @DELETE
    @Path("/{id}")
    public Response delete(@PathParam("id") Integer id) {
        if (service.delete(id)) {
            return Response.noContent().build();
        }
        return Response.status(Response.Status.NOT_FOUND).build();
    }
}
