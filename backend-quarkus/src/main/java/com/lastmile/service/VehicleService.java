package com.lastmile.service;

import com.lastmile.entity.Vehicle;
import com.lastmile.repository.VehicleRepository;
import jakarta.enterprise.context.ApplicationScoped;
import jakarta.inject.Inject;
import jakarta.transaction.Transactional;
import java.util.List;

@ApplicationScoped
public class VehicleService {

    @Inject
    VehicleRepository repository;

    public List<Vehicle> getAll() {
        return repository.listAll();
    }

    public Vehicle getById(Integer id) {
        return repository.findById(id);
    }

    @Transactional
    public Vehicle create(Vehicle entity) {
        repository.persist(entity);
        return entity;
    }

    @Transactional
    public Vehicle update(Integer id, Vehicle entity) {
        Vehicle existing = repository.findById(id);
        if (existing == null) return null;
        // Basic update - for a real app, map fields here
        return existing;
    }

    @Transactional
    public boolean delete(Integer id) {
        return repository.deleteById(id);
    }
}
