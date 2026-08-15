package com.lastmile.entity;

import com.lastmile.enums.OrderStatus;
import io.quarkus.hibernate.orm.panache.PanacheEntityBase;
import jakarta.persistence.*;
import org.hibernate.annotations.JdbcTypeCode;
import org.hibernate.type.SqlTypes;

/**
 * JPA Entity ánh xạ tới bảng "orders" (dùng chung với FastAPI).
 */
@Entity
@Table(name = "orders")
public class Order extends PanacheEntityBase {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    public Integer id;

    @Column(name = "code", unique = true, nullable = false, length = 20)
    public String code;

    @Column(name = "customer_name", nullable = false, length = 100)
    public String customerName;

    @Column(name = "customer_phone", length = 20)
    public String customerPhone;

    @Column(name = "address", nullable = false, length = 255)
    public String address;

    @Column(name = "latitude", nullable = false)
    public Double latitude;

    @Column(name = "longitude", nullable = false)
    public Double longitude;

    @Column(name = "osm_node_id", length = 50)
    public String osmNodeId;

    @Column(name = "demand", nullable = false)
    public Integer demand;

    @Column(name = "volume")
    public Double volume;

    @Column(name = "service_time")
    public Integer serviceTime;

    @Column(name = "time_window_start", nullable = false)
    public Integer timeWindowStart;

    @Column(name = "time_window_end", nullable = false)
    public Integer timeWindowEnd;

    @Column(name = "priority")
    public Integer priority;

    @Enumerated(EnumType.STRING)
    @JdbcTypeCode(SqlTypes.NAMED_ENUM)
    @Column(name = "status", columnDefinition = "orderstatus")
    public OrderStatus status;

    @Column(name = "note", length = 255)
    public String note;
}
