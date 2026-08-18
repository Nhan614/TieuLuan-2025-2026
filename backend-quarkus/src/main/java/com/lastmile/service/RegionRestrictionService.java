package com.lastmile.service;

import com.lastmile.entity.RegionRestriction;
import com.lastmile.repository.RegionRestrictionRepository;
import jakarta.enterprise.context.ApplicationScoped;
import jakarta.inject.Inject;
import jakarta.transaction.Transactional;
import java.util.List;

@ApplicationScoped
public class RegionRestrictionService {

    @Inject
    RegionRestrictionRepository repository;

    public List<RegionRestriction> getAll() {
        return repository.listAll();
    }

    public RegionRestriction getById(Integer id) {
        return repository.findById(id);
    }

    @Transactional
    public RegionRestriction create(RegionRestriction entity) {
        repository.persist(entity);
        return entity;
    }

    @Transactional
    public RegionRestriction update(Integer id, RegionRestriction entity) {
        RegionRestriction existing = repository.findById(id);
        if (existing == null)
            return null;
        // Basic update - for a real app, map fields here
        return existing;
    }

    @Transactional
    public boolean delete(Integer id) {
        return repository.deleteById(id);
    }
}
