package com.lastmile.service;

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
    public Order create(Order entity) {
        repository.persist(entity);
        return entity;
    }

    @Transactional
    public Order update(Integer id, Order entity) {
        Order existing = repository.findById(id);
        if (existing == null) return null;
        // Basic update - for a real app, map fields here
        return existing;
    }

    @Transactional
    public boolean delete(Integer id) {
        return repository.deleteById(id);
    }
}
