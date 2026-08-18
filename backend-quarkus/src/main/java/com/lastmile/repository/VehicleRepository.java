package com.lastmile.repository;

import com.lastmile.entity.Vehicle;
import io.quarkus.hibernate.orm.panache.PanacheRepositoryBase;
import jakarta.enterprise.context.ApplicationScoped;

import java.util.List;

@ApplicationScoped
public class VehicleRepository implements PanacheRepositoryBase<Vehicle, Integer> {

    /**
     * Láº¥y táº¥t cáº£ xe Ä‘ang hoáº¡t Ä‘á»™ng (is_active = 1).
     */
    public List<Vehicle> findAvailable() {
        return list("isActive", 1);
    }
}
