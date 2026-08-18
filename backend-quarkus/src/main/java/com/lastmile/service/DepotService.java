package com.lastmile.service;

import com.lastmile.entity.Depot;
import com.lastmile.repository.DepotRepository;
import jakarta.enterprise.context.ApplicationScoped;
import jakarta.inject.Inject;
import jakarta.transaction.Transactional;
import java.util.List;

@ApplicationScoped
public class DepotService {

    @Inject
    DepotRepository repository;

    public List<Depot> getAll() {
        return repository.listAll();
    }

    public Depot getById(Integer id) {
        return repository.findById(id);
    }

    @Transactional
    public Depot create(Depot entity) {
        repository.persist(entity);
        return entity;
    }

    @Transactional
    public Depot update(Integer id, Depot entity) {
        Depot existing = repository.findById(id);
        if (existing == null) return null;
        // Basic update - for a real app, map fields here
        return existing;
    }

    @Transactional
    public boolean delete(Integer id) {
        return repository.deleteById(id);
    }
}
