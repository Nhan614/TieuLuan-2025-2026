package com.lastmile.entity;

import com.lastmile.enums.VehicleType;
import io.quarkus.hibernate.orm.panache.PanacheEntityBase;
import jakarta.persistence.*;

/**
 * JPA Entity ánh xạ tới bảng "vehicles" (dùng chung với FastAPI).
 */
@Entity
@Table(name = "vehicles")
public class Vehicle extends PanacheEntityBase {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    public Integer id;

    @Column(name = "code", unique = true, nullable = false, length = 20)
    public String code;

    @Column(name = "name", nullable = false, length = 100)
    public String name;

    @Enumerated(EnumType.STRING)
    @org.hibernate.annotations.JdbcTypeCode(org.hibernate.type.SqlTypes.NAMED_ENUM)
    @Column(name = "vehicle_type", columnDefinition = "vehicletype", nullable = false)
    public VehicleType vehicleType;

    @Column(name = "capacity", nullable = false)
    public Integer capacity;

    @Column(name = "gross_weight", nullable = false)
    public Integer grossWeight;

    @Column(name = "max_volume")
    public Double maxVolume;

    @Column(name = "length")
    public Double length;

    @Column(name = "width")
    public Double width;

    @Column(name = "height")
    public Double height;

    @Column(name = "average_speed")
    public Integer averageSpeed;

    @Column(name = "max_distance")
    public Integer maxDistance;

    @Column(name = "working_start")
    public Integer workingStart;

    @Column(name = "working_end")
    public Integer workingEnd;

    @Column(name = "is_active")
    public Integer isActive;

    @ManyToOne(fetch = FetchType.LAZY)
    @JoinColumn(name = "depot_id", nullable = false)
    public Depot depot;
}
