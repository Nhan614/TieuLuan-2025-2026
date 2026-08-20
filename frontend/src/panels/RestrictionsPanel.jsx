import React, { useEffect, useState } from 'react';
import { restrictionsApi } from '../api/apiClient';

const fmt = (min) => {
  if (min == null) return '--:--';
  return `${String(Math.floor(min / 60)).padStart(2, '0')}:${String(min % 60).padStart(2, '0')}`;
};

const TYPE_COLORS = {
  REGION: { color: 'var(--color-warning)', bg: 'rgba(245,158,11,0.1)', border: 'rgba(245,158,11,0.3)' },
  ROAD:   { color: 'var(--color-danger)',  bg: 'rgba(239,68,68,0.1)',  border: 'rgba(239,68,68,0.3)' },
};

const RestrictionsPanel = ({ backend }) => {
  const [items, setItems]     = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError]     = useState(null);
  const [filter, setFilter]   = useState('ALL');

  useEffect(() => {
    setLoading(true);
    setError(null);
    restrictionsApi.getAll(backend)
      .then(res => setItems(Array.isArray(res) ? res : (res?.data || [])))
      .catch(err => setError(err.message))
      .finally(() => setLoading(false));
  }, [backend]);

  const filtered = filter === 'ALL'
    ? items
    : items.filter(r => r.restriction_type === filter || r.type === filter);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%', overflow: 'hidden' }}>
      {/* Filter */}
      <div style={{ padding: '10px 12px', borderBottom: '1px solid var(--color-border-dim)', flexShrink: 0 }}>
        <div style={{ display: 'flex', gap: '4px' }}>
          {['ALL', 'REGION', 'ROAD'].map(t => (
            <button key={t} className={`filter-pill ${filter === t ? 'active' : ''}`} onClick={() => setFilter(t)}>
              {t === 'ALL' ? `Tất cả (${items.length})` : t === 'REGION' ? `🗺️ Vùng` : `🛣️ Đường`}
            </button>
          ))}
        </div>
      </div>

      {/* List */}
      <div style={{ flex: 1, overflowY: 'auto', padding: '10px 12px' }}>
        {loading && <div className="loading-text">⏳ Đang tải vùng hạn chế...</div>}
        {error   && <div className="error-box">⚠️ {error}</div>}
        {!loading && !error && filtered.length === 0 && (
          <div className="empty-state"><span className="icon">🚦</span>Không có hạn chế lưu thông nào</div>
        )}

        {filtered.map((r, idx) => {
          const rType = r.restriction_type || r.type || 'REGION';
          const c     = TYPE_COLORS[rType] || TYPE_COLORS.REGION;
          
          // Support both FastAPI (snake_case) and Quarkus (camelCase)
          const startTime = r.start_time ?? r.startTime;
          const endTime = r.end_time ?? r.endTime;
          const maxWeight = r.max_gross_weight ?? r.maxGrossWeight;
          
          let vehicles = [];
          if (Array.isArray(r.vehicle_types)) vehicles = r.vehicle_types;
          else if (Array.isArray(r.vehicle_type_list)) vehicles = r.vehicle_type_list;
          else if (r.vehicle_types && typeof r.vehicle_types === 'string') vehicles = [r.vehicle_types];
          else if (r.vehicle_type) vehicles = [r.vehicle_type];
          else if (r.vehicleType) vehicles = [r.vehicleType];

          return (
            <div key={r.id || idx} className="card fade-in" style={{
              padding: '10px 12px',
              borderLeft: `4px solid ${c.color}`,
            }}>
              {/* Header */}
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px' }}>
                <strong style={{ fontSize: '12px', color: 'var(--color-text)' }}>
                  {rType === 'REGION' ? '🗺️' : '🛣️'} {r.name || r.road_name || `Hạn chế #${r.id || idx + 1}`}
                </strong>
                <span style={{
                  fontSize: '9px', fontWeight: '700', padding: '2px 6px', borderRadius: '3px',
                  backgroundColor: c.bg, color: c.color, border: `1px solid ${c.border}`,
                }}>
                  {rType}
                </span>
              </div>

              {/* Time window */}
              <div style={{ fontSize: '11px', color: 'var(--color-text-2)', marginBottom: '5px' }}>
                ⏰ Cấm: <b>{fmt(startTime)} – {fmt(endTime)}</b>
              </div>

              {/* Vehicles affected */}
              {vehicles.length > 0 && (
                <div style={{ display: 'flex', gap: '4px', flexWrap: 'wrap', marginBottom: '4px' }}>
                  <span style={{ fontSize: '10px', color: 'var(--color-text-muted)' }}>Xe bị cấm:</span>
                  {vehicles.map(vt => (
                    <span key={vt} style={{
                      fontSize: '10px', padding: '1px 6px', borderRadius: '3px',
                      backgroundColor: 'rgba(239,68,68,0.12)',
                      color: 'var(--color-danger)',
                      border: '1px solid rgba(239,68,68,0.25)',
                      fontWeight: '600',
                    }}>
                      {vt}
                    </span>
                  ))}
                </div>
              )}

              {/* Gross weight restriction */}
              {maxWeight != null && (
                <div style={{ fontSize: '10px', color: 'var(--color-text-muted)' }}>
                  ⚖️ Áp dụng xe ≥ {maxWeight} kg tổng trọng
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
};

export default RestrictionsPanel;
