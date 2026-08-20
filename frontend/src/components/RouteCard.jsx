import React from 'react';

/**
 * RouteCard – card một xe trong sidebar
 * Hiển thị: code xe, loại xe, tiến độ tải trọng, km/phút/đơn, nút Focus
 */

const VEHICLE_META = {
  MOTORBIKE: { label: '🛵 Xe Máy',    badgeClass: 'badge badge-motorbike' },
  VAN:       { label: '🚐 Xe Van',    badgeClass: 'badge badge-van' },
  TRUCK:     { label: '🚚 Xe Tải',    badgeClass: 'badge badge-truck' },
};

const getVehicleMeta = (route) => {
  const raw = route.vehicle_type ?? route.vehicleType;
  const t = typeof raw === 'object' ? raw?.value : raw;
  const key = String(t || '').toUpperCase();
  if (key.includes('MOTORBIKE')) return VEHICLE_META.MOTORBIKE;
  if (key.includes('VAN'))       return VEHICLE_META.VAN;
  return VEHICLE_META.TRUCK;
};

const RouteCard = ({ route, isVisible, onToggle, onFocus }) => {
  const meta = getVehicleMeta(route);
  const weightCap  = route.weight_capacity || 1000;
  const weightUsed = route.weight_used || route.demand || 0;
  const weightPct  = Math.min(100, Math.round((weightUsed / weightCap) * 100));
  const orders     = route.orders || route.stops || [];
  const distKm     = ((route.distance || 0) / 1000).toFixed(1);
  const durMin     = Math.round((route.duration || 0) / 60);

  const handleFocus = (e) => {
    e.stopPropagation();
    if (!orders.length) return;
    // Tính centroid của các điểm dừng
    const lats = orders.map(o => o.lat);
    const lons = orders.map(o => o.lon);
    const centerLat = lats.reduce((a, b) => a + b, 0) / lats.length;
    const centerLon = lons.reduce((a, b) => a + b, 0) / lons.length;
    onFocus?.({ center: [centerLat, centerLon], zoom: 14 });
  };

  return (
    <div
      className="card clickable fade-in"
      onClick={onToggle}
      style={{
        borderLeft: `4px solid ${isVisible ? route.color : '#334155'}`,
        opacity: isVisible ? 1 : 0.45,
        padding: '11px 12px',
      }}
    >
      {/* Row 1: Code + badge + checkbox */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '7px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
          <input
            type="checkbox"
            checked={isVisible}
            readOnly
            style={{ cursor: 'pointer', accentColor: route.color }}
          />
          <span style={{ fontSize: '13px', fontWeight: '700', color: 'var(--color-text)' }}>
            {route.vehicle_code}
          </span>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
          <span className={meta.badgeClass}>{meta.label}</span>
          {orders.length > 0 && (
            <button
              className="btn btn-primary"
              onClick={handleFocus}
              title="Fly bản đồ đến tuyến này"
              style={{ padding: '2px 7px', fontSize: '10px' }}
            >
              🔍
            </button>
          )}
        </div>
      </div>

      {/* Weight progress */}
      <div style={{ margin: '6px 0' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '10px', color: 'var(--color-text-2)', marginBottom: '3px' }}>
          <span>Tải trọng</span>
          <b style={{ color: weightPct > 90 ? 'var(--color-danger)' : 'var(--color-text)' }}>
            {weightUsed}/{weightCap} kg ({weightPct}%)
          </b>
        </div>
        <div className="progress-track">
          <div
            className="progress-fill"
            style={{
              width: `${weightPct}%`,
              backgroundColor: weightPct > 90 ? 'var(--color-danger)' : 'var(--color-success)',
            }}
          />
        </div>
      </div>

      {/* Row 3: Stats */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: '11px', color: 'var(--color-text-muted)', marginTop: '6px' }}>
        <span>📏 {distKm} km · ⏱ {durMin} phút</span>
        <span style={{ color: 'var(--color-primary)', fontWeight: '700' }}>
          {orders.length} đơn
        </span>
      </div>
    </div>
  );
};

export default RouteCard;
