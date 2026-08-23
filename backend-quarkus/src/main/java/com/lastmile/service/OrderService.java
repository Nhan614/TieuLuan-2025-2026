package com.lastmile.service;

import com.lastmile.dto.OrderCreateDTO;
import com.lastmile.dto.OrderUpdateDTO;
import com.lastmile.entity.Order;
import com.lastmile.repository.OrderRepository;
import jakarta.enterprise.context.ApplicationScoped;
import jakarta.inject.Inject;
import jakarta.transaction.Transactional;
import java.util.List;

@ApplicationScoped
public class OrderService {

    @Inject
    OrderRepository repository;

    public List<Order> getAll() {
        return repository.listAll();
    }

    public List<Order> getPendingOrders() {
        return repository.findPending();
    }

    public Order getById(Integer id) {
        return repository.findById(id);
    }

    @Transactional
    public Order create(OrderCreateDTO dto) {
        Order entity = new Order();
        entity.code           = dto.code != null ? dto.code.strip().toUpperCase() : null;
        entity.customerName   = dto.customerName;
        entity.customerPhone  = dto.customerPhone;
        entity.address        = dto.address;
        entity.latitude       = dto.latitude;
        entity.longitude      = dto.longitude;
        entity.osmNodeId      = dto.osmNodeId;
        entity.demand         = dto.demand;
        entity.volume         = dto.volume;
        entity.serviceTime    = dto.serviceTime != null ? dto.serviceTime : 5;
        entity.timeWindowStart = dto.timeWindowStart;
        entity.timeWindowEnd   = dto.timeWindowEnd;
        entity.priority       = dto.priority != null ? dto.priority : 1;
        entity.status         = dto.status;
        entity.note           = dto.note;
        repository.persist(entity);
        return entity;
    }

    @Transactional
    public Order update(Integer id, OrderUpdateDTO dto) {
        Order existing = repository.findById(id);
        if (existing == null) return null;

        if (dto.customerName   != null) existing.customerName   = dto.customerName;
        if (dto.customerPhone  != null) existing.customerPhone  = dto.customerPhone;
        if (dto.address        != null) existing.address        = dto.address;
        if (dto.latitude       != null) existing.latitude       = dto.latitude;
        if (dto.longitude      != null) existing.longitude      = dto.longitude;
        if (dto.osmNodeId      != null) existing.osmNodeId      = dto.osmNodeId;
        if (dto.demand         != null) existing.demand         = dto.demand;
        if (dto.volume         != null) existing.volume         = dto.volume;
        if (dto.serviceTime    != null) existing.serviceTime    = dto.serviceTime;
        if (dto.timeWindowStart != null) existing.timeWindowStart = dto.timeWindowStart;
        if (dto.timeWindowEnd   != null) existing.timeWindowEnd   = dto.timeWindowEnd;
        if (dto.priority       != null) existing.priority       = dto.priority;
        if (dto.status         != null) existing.status         = dto.status;
        if (dto.note           != null) existing.note           = dto.note;

        return existing;
    }

    @Transactional
    public boolean delete(Integer id) {
        return repository.deleteById(id);
    }
}
