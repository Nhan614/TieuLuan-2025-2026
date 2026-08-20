import React, { useEffect, useState } from 'react';
import { vehiclesApi } from '../api/apiClient';

const TYPE_META = {
  MOTORBIKE: { label: '🛵 Xe Máy',  badgeClass: 'badge badge-motorbike' },
  VAN:       { label: '🚐 Xe Van',  badgeClass: 'badge badge-van' },
  TRUCK:     { label: '🚚 Xe Tải',  badgeClass: 'badge badge-truck' },
};

const fmt = (min) =>
  `${String(Math.floor(min / 60)).padStart(2, '0')}:${String(min % 60).padStart(2, '0')}`;

const VehiclesPanel = ({ backend }) => {
  const [vehicles, setVehicles] = useState([]);
  const [loading, setLoading]   = useState(true);
  const [error, setError]       = useState(null);
  const [filter, setFilter]     = useState('ALL');

  useEffect(() => {
    setLoading(true);
    setError(null);
    vehiclesApi.getAll(backend)
      .then(res => setVehicles(Array.isArray(res) ? res : (res?.data || [])))
      .catch(err => setError(err.message))
      .finally(() => setLoading(false));
  }, [backend]);

  const types    = ['ALL', 'MOTORBIKE', 'VAN', 'TRUCK'];
  const filtered = filter === 'ALL'
    ? vehicles
    : vehicles.filter(v => {
        const raw = v.vehicle_type ?? v.vehicleType;
        const t = typeof raw === 'object' ? raw?.value : raw;
        return String(t).toUpperCase() === filter;
      });

  const countByType = (t) => vehicles.filter(v => {
    const raw = v.vehicle_type ?? v.vehicleType;
    const vt = typeof raw === 'object' ? raw?.value : raw;
    return String(vt).toUpperCase() === t;
  }).length;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%', overflow: 'hidden' }}>
      {/* Filter */}
      <div style={{ padding: '10px 12px', borderBottom: '1px solid var(--color-border-dim)', flexShrink: 0 }}>
        <div style={{ display: 'flex', gap: '4px' }}>
          {types.map(t => (
            <button
              key={t}
              className={`filter-pill ${filter === t ? 'active' : ''}`}
              onClick={() => setFilter(t)}
            >
              {t === 'ALL'
                ? `Tất cả (${vehicles.length})`
                : `${TYPE_META[t]?.label.split(' ')[0]} ${t === 'MOTORBIKE' ? 'Máy' : t === 'VAN' ? 'Van' : 'Tải'} (${countByType(t)})`}
            </button>
          ))}
        </div>
      </div>

      {/* List */}
      <div style={{ flex: 1, overflowY: 'auto', padding: '10px 12px' }}>
        {loading && <div className="loading-text">⏳ Đang tải danh sách xe...</div>}
        {error   && <div className="error-box">⚠️ {error}</div>}
        {!loading && !error && filtered.length === 0 && (
          <div className="empty-state"><span className="icon">🚛</span>Không có xe nào</div>
        )}

        {filtered.map((v) => {
          const raw = v.vehicle_type ?? v.vehicleType;
          const rawType = typeof raw === 'object' ? raw?.value : raw;
          const typeKey = String(rawType).toUpperCase();
          const meta    = TYPE_META[typeKey] || TYPE_META.TRUCK;
          const isActive = v.is_active === 1 || v.is_active === true;

          return (
            <div key={v.id} className="card fade-in" style={{
              padding: '10px 12px',
              borderLeft: `4px solid ${isActive ? 'var(--color-success)' : 'var(--color-text-muted)'}`,
              opacity: isActive ? 1 : 0.6,
            }}>
              {/* Header */}
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px' }}>
                <span style={{ fontSize: '13px', fontWeight: '700', color: 'var(--color-text)' }}>
                  {v.code}
                </span>
                <div style={{ display: 'flex', gap: '5px', alignItems: 'center' }}>
                  <span className={meta.badgeClass}>{meta.label}</span>
                  <span style={{
                    fontSize: '9px', fontWeight: '700', padding: '1px 5px', borderRadius: '3px',
                    backgroundColor: isActive ? 'rgba(16,185,129,0.15)' : 'rgba(100,116,139,0.15)',
                    color: isActive ? 'var(--color-success)' : 'var(--color-text-muted)',
                    border: `1px solid ${isActive ? 'rgba(16,185,129,0.3)' : 'rgba(100,116,139,0.3)'}`,
                  }}>
                    {isActive ? 'ACTIVE' : 'INACTIVE'}
                  </span>
                </div>
              </div>

              {/* Name */}
              <div style={{ fontSize: '11px', color: 'var(--color-text-2)', marginBottom: '6px' }}>
                {v.name}
              </div>

              {/* Specs */}
              <div style={{ display: 'flex', gap: '6px', flexWrap: 'wrap' }}>
                <Tag label="⚖️" value={`${v.capacity} kg`} />
                {v.max_volume != null && <Tag label="📦" value={`${v.max_volume} m³`} />}
                <Tag label="🕐" value={`${fmt(v.working_start ?? 480)} – ${fmt(v.working_end ?? 1080)}`} />
                {v.average_speed != null && <Tag label="🏎️" value={`${v.average_speed} km/h`} />}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};

const Tag = ({ label, value }) => (
  <span style={{
    display: 'inline-flex', alignItems: 'center', gap: '3px',
    fontSize: '10px', color: 'var(--color-text-2)',
    backgroundColor: 'var(--color-surface)',
    border: '1px solid var(--color-border-dim)',
    padding: '2px 6px', borderRadius: '4px',
  }}>
    {label} {value}
  </span>
);

export default VehiclesPanel;
