package com.lastmile.repository;

import com.lastmile.entity.Order;
import com.lastmile.enums.OrderStatus;
import io.quarkus.hibernate.orm.panache.PanacheRepositoryBase;
import jakarta.enterprise.context.ApplicationScoped;

import java.util.List;

@ApplicationScoped
public class OrderRepository implements PanacheRepositoryBase<Order, Integer> {

    /**
     * Láº¥y táº¥t cáº£ Ä‘Æ¡n hÃ ng Ä‘ang chá» xá»­ lÃ½ (status = PENDING).
     */
    public List<Order> findPending() {
        return list("status", OrderStatus.PENDING);
    }
}
