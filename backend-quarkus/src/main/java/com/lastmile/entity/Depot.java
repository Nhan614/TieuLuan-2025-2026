package com.lastmile.entity;

import io.quarkus.hibernate.orm.panache.PanacheEntityBase;
import jakarta.persistence.*;
import com.fasterxml.jackson.annotation.JsonIgnore;

import java.util.List;

/**
 * JPA Entity ánh xạ tới bảng "depots" (dùng chung với FastAPI).
 * Chỉ đọc – không tạo / xóa bảng.
 */
@Entity
@Table(name = "depots")
public class Depot extends PanacheEntityBase {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    public Integer id;

    @Column(name = "code", unique = true, nullable = false, length = 20)
    public String code;

    @Column(name = "name", nullable = false, length = 100)
    public String name;

    @Column(name = "address", nullable = false, length = 255)
    public String address;

    @Column(name = "latitude", nullable = false)
    public Double latitude;

    @Column(name = "longitude", nullable = false)
    public Double longitude;

    @Column(name = "working_start")
    public Integer workingStart;

    @Column(name = "working_end")
    public Integer workingEnd;

    @Column(name = "is_active")
    public Integer isActive;

    @JsonIgnore
    @OneToMany(mappedBy = "depot", fetch = FetchType.LAZY)
    public List<Vehicle> vehicles;
}
