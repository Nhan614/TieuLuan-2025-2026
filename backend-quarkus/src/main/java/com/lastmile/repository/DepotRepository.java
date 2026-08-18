package com.lastmile.repository;

import com.lastmile.entity.Depot;
import io.quarkus.hibernate.orm.panache.PanacheRepositoryBase;
import jakarta.enterprise.context.ApplicationScoped;

import java.util.Optional;

@ApplicationScoped
public class DepotRepository implements PanacheRepositoryBase<Depot, Integer> {

    /**
     * Lấy depot đầu tiên đang hoạt động (is_active = 1).
     */
    public Optional<Depot> findDefault() {
        return find("isActive", 1).firstResultOptional();
    }
}
