package com.lastmile.entity;

import com.lastmile.enums.VehicleType;
import io.quarkus.hibernate.orm.panache.PanacheEntityBase;
import jakarta.persistence.*;
import org.hibernate.annotations.JdbcTypeCode;
import org.hibernate.type.SqlTypes;

@Entity
@Table(name = "region_restrictions")
public class RegionRestriction extends PanacheEntityBase {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    public Integer id;

    @Column(name = "code", unique = true, nullable = false, length = 20)
    public String code;

    @Column(name = "name", nullable = false, length = 100)
    public String name;

    @Enumerated(EnumType.STRING)
    @JdbcTypeCode(SqlTypes.NAMED_ENUM)
    @Column(name = "vehicle_type", columnDefinition = "vehicletype", nullable = false)
    public VehicleType vehicleType;

    @Column(name = "max_gross_weight", nullable = false)
    public Integer maxGrossWeight;

    @Column(name = "start_time", nullable = false)
    public Integer startTime;

    @Column(name = "end_time", nullable = false)
    public Integer endTime;

    @Column(name = "geometry", nullable = false, columnDefinition = "TEXT")
    public String geometry;

    @Column(name = "description", length = 255)
    public String description;
}
