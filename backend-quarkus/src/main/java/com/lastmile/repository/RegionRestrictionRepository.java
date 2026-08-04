package com.lastmile.repository;

import com.lastmile.entity.RegionRestriction;
import io.quarkus.hibernate.orm.panache.PanacheRepositoryBase;
import jakarta.enterprise.context.ApplicationScoped;
import java.util.List;

@ApplicationScoped
public class RegionRestrictionRepository implements PanacheRepositoryBase<RegionRestriction, Integer> {
    
    public List<RegionRestriction> findAllRestrictions() {
        return listAll();
    }
}
