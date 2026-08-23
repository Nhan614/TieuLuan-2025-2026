package com.lastmile.service;

import com.lastmile.dto.DepotCreateDTO;
import com.lastmile.dto.DepotUpdateDTO;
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
    public Depot create(DepotCreateDTO dto) {
        Depot entity = new Depot();
        entity.code         = dto.code != null ? dto.code.strip().toUpperCase() : null;
        entity.name         = dto.name;
        entity.address      = dto.address;
        entity.latitude     = dto.latitude;
        entity.longitude    = dto.longitude;
        entity.workingStart = dto.workingStart != null ? dto.workingStart : 480;
        entity.workingEnd   = dto.workingEnd   != null ? dto.workingEnd   : 1080;
        entity.isActive     = dto.isActive     != null ? dto.isActive     : 1;
        repository.persist(entity);
        return entity;
    }

    @Transactional
    public Depot update(Integer id, DepotUpdateDTO dto) {
        Depot existing = repository.findById(id);
        if (existing == null) return null;

        if (dto.name         != null) existing.name         = dto.name;
        if (dto.address      != null) existing.address      = dto.address;
        if (dto.latitude     != null) existing.latitude     = dto.latitude;
        if (dto.longitude    != null) existing.longitude    = dto.longitude;
        if (dto.workingStart != null) existing.workingStart = dto.workingStart;
        if (dto.workingEnd   != null) existing.workingEnd   = dto.workingEnd;
        if (dto.isActive     != null) existing.isActive     = dto.isActive;

        return existing;
    }

    @Transactional
    public boolean delete(Integer id) {
        return repository.deleteById(id);
    }
}
