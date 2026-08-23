package com.lastmile.service;

import com.lastmile.dto.RegionRestrictionCreateDTO;
import com.lastmile.dto.RegionRestrictionUpdateDTO;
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
    public RegionRestriction create(RegionRestrictionCreateDTO dto) {
        RegionRestriction entity = new RegionRestriction();
        entity.code           = dto.code != null ? dto.code.strip().toUpperCase() : null;
        entity.name           = dto.name;
        entity.vehicleType    = dto.vehicleType;
        entity.maxGrossWeight = dto.maxGrossWeight;
        entity.startTime      = dto.startTime;
        entity.endTime        = dto.endTime;
        entity.geometry       = dto.geometry;
        entity.description    = dto.description;
        repository.persist(entity);
        return entity;
    }

    @Transactional
    public RegionRestriction update(Integer id, RegionRestrictionUpdateDTO dto) {
        RegionRestriction existing = repository.findById(id);
        if (existing == null) return null;

        if (dto.name           != null) existing.name           = dto.name;
        if (dto.vehicleType    != null) existing.vehicleType    = dto.vehicleType;
        if (dto.maxGrossWeight != null) existing.maxGrossWeight = dto.maxGrossWeight;
        if (dto.startTime      != null) existing.startTime      = dto.startTime;
        if (dto.endTime        != null) existing.endTime        = dto.endTime;
        if (dto.geometry       != null) existing.geometry       = dto.geometry;
        if (dto.description    != null) existing.description    = dto.description;

        return existing;
    }

    @Transactional
    public boolean delete(Integer id) {
        return repository.deleteById(id);
    }
}
