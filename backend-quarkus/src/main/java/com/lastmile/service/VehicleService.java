package com.lastmile.service;

import com.lastmile.dto.VehicleCreateDTO;
import com.lastmile.dto.VehicleUpdateDTO;
import com.lastmile.entity.Depot;
import com.lastmile.entity.Vehicle;
import com.lastmile.repository.DepotRepository;
import com.lastmile.repository.VehicleRepository;
import jakarta.enterprise.context.ApplicationScoped;
import jakarta.inject.Inject;
import jakarta.transaction.Transactional;
import jakarta.ws.rs.BadRequestException;
import java.util.List;

@ApplicationScoped
public class VehicleService {

    @Inject
    VehicleRepository repository;

    @Inject
    DepotRepository depotRepository;

    public List<Vehicle> getAll() {
        return repository.listAll();
    }

    public Vehicle getById(Integer id) {
        return repository.findById(id);
    }

    @Transactional
    public Vehicle create(VehicleCreateDTO dto) {
        Depot depot = depotRepository.findById(dto.depotId);
        if (depot == null) {
            throw new BadRequestException("Depot với id=" + dto.depotId + " không tồn tại");
        }

        Vehicle entity = new Vehicle();
        entity.code         = dto.code != null ? dto.code.strip().toUpperCase() : null;
        entity.name         = dto.name;
        entity.vehicleType  = dto.vehicleType;
        entity.capacity     = dto.capacity;
        entity.grossWeight  = dto.grossWeight;
        entity.maxVolume    = dto.maxVolume;
        entity.length       = dto.length;
        entity.width        = dto.width;
        entity.height       = dto.height;
        entity.averageSpeed = dto.averageSpeed != null ? dto.averageSpeed : 40;
        entity.workingStart = dto.workingStart != null ? dto.workingStart : 480;
        entity.workingEnd   = dto.workingEnd   != null ? dto.workingEnd   : 1080;
        entity.depot        = depot;
        entity.isActive     = dto.isActive != null ? dto.isActive : 1;
        repository.persist(entity);
        return entity;
    }

    @Transactional
    public Vehicle update(Integer id, VehicleUpdateDTO dto) {
        Vehicle existing = repository.findById(id);
        if (existing == null) return null;

        if (dto.name         != null) existing.name         = dto.name;
        if (dto.vehicleType  != null) existing.vehicleType  = dto.vehicleType;
        if (dto.capacity     != null) existing.capacity     = dto.capacity;
        if (dto.grossWeight  != null) existing.grossWeight  = dto.grossWeight;
        if (dto.maxVolume    != null) existing.maxVolume    = dto.maxVolume;
        if (dto.length       != null) existing.length       = dto.length;
        if (dto.width        != null) existing.width        = dto.width;
        if (dto.height       != null) existing.height       = dto.height;
        if (dto.averageSpeed != null) existing.averageSpeed = dto.averageSpeed;
        if (dto.workingStart != null) existing.workingStart = dto.workingStart;
        if (dto.workingEnd   != null) existing.workingEnd   = dto.workingEnd;
        if (dto.isActive     != null) existing.isActive     = dto.isActive;
        if (dto.depotId      != null) {
            Depot depot = depotRepository.findById(dto.depotId);
            if (depot == null) {
                throw new BadRequestException("Depot với id=" + dto.depotId + " không tồn tại");
            }
            existing.depot = depot;
        }

        return existing;
    }

    @Transactional
    public boolean delete(Integer id) {
        return repository.deleteById(id);
    }
}
