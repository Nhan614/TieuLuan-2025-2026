package com.lastmile.repository;

import com.lastmile.entity.Vehicle;
import io.quarkus.hibernate.orm.panache.PanacheRepository;
import jakarta.enterprise.context.ApplicationScoped;

import java.util.List;

@ApplicationScoped
public class VehicleRepository implements PanacheRepository<Vehicle> {

    /**
     * Lấy tất cả xe đang hoạt động (is_active = 1).
     */
    public List<Vehicle> findAvailable() {
        return list("isActive", 1);
    }
}
