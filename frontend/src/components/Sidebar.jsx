import React, { useMemo, useState } from 'react';
import RouteCard from './RouteCard';
import UnassignedCard from './UnassignedCard';
import SummaryStats from './SummaryStats';
import OrdersPanel from '../panels/OrdersPanel';
import VehiclesPanel from '../panels/VehiclesPanel';
import DepotsPanel from '../panels/DepotsPanel';
import RestrictionsPanel from '../panels/RestrictionsPanel';

/**
 * Sidebar – panel bên trái toàn bộ
 * Tabs: ROUTES | UNASSIGNED | ORDERS | VEHICLES | DEPOTS | RESTRICTIONS
 */

const TABS = [
  { key: 'ROUTES',       label: '🚚 Tuyến',    activeClass: 'active' },
  { key: 'UNASSIGNED',   label: '⚠️ Chưa Gán', activeClass: 'active-warning' },
  { key: 'ORDERS',       label: '📦 Đơn',       activeClass: 'active' },
  { key: 'VEHICLES',     label: '🚛 Xe',         activeClass: 'active' },
  { key: 'DEPOTS',       label: '🏢 Kho',        activeClass: 'active' },
  { key: 'RESTRICTIONS', label: '🚦 Cấm',        activeClass: 'active-warning' },
];

const FILTER_CATS = ['ALL', 'MOTORBIKE', 'VAN', 'TRUCK'];
const FILTER_LABELS = { ALL: 'Tất cả', MOTORBIKE: '🛵 Máy', VAN: '🚐 Van', TRUCK: '🚚 Tải' };

const getVehicleType = (route) => {
  const raw = typeof route.vehicle_type === 'object' ? route.vehicle_type?.value : route.vehicle_type;
  const s   = String(raw || '').toUpperCase();
  if (s.includes('MOTORBIKE')) return 'MOTORBIKE';
  if (s.includes('VAN'))       return 'VAN';
  return 'TRUCK';
};

const Sidebar = ({
  data,
  loading,
  error,
  visibleVehicles,
  onToggleVehicle,
  onShowAll,
  onHideAll,
  onFocusRoute,
  backend,
  unassignedCount,
}) => {
  const [activeTab,      setActiveTab]      = useState('ROUTES');
  const [filterCategory, setFilterCategory] = useState('ALL');

  // Filtered routes by vehicle type
  const filteredRoutes = useMemo(() => {
    if (!data?.routes) return [];
    if (filterCategory === 'ALL') return data.routes;
    return data.routes.filter(r => getVehicleType(r) === filterCategory);
  }, [data, filterCategory]);

  const routeCount       = data?.routes?.length || 0;
  const visibleCount     = data?.routes?.filter(r => visibleVehicles.has(r.vehicle_code)).length || 0;
  const unassigned       = data?.unassigned_orders || [];

  return (
    <div style={{
      width: 'var(--sidebar-width)',
      backgroundColor: 'var(--color-surface)',
      borderRight: '1px solid var(--color-border)',
      display: 'flex',
      flexDirection: 'column',
      flexShrink: 0,
      zIndex: 1000,
      overflow: 'hidden',
    }}>
      {/* Tab bar – 2 rows */}
      <div style={{ flexShrink: 0 }}>
        {/* Row 1 */}
        <div className="tab-bar">
          {TABS.slice(0, 3).map(tab => (
            <button
              key={tab.key}
              className={`tab-btn ${activeTab === tab.key ? tab.activeClass : ''}`}
              onClick={() => setActiveTab(tab.key)}
            >
              {tab.key === 'ROUTES'     ? `🚚 Tuyến (${routeCount})` :
               tab.key === 'UNASSIGNED' ? `⚠️ Chưa Gán (${unassignedCount})` :
               tab.label}
            </button>
          ))}
        </div>
        {/* Row 2 */}
        <div className="tab-bar">
          {TABS.slice(3).map(tab => (
            <button
              key={tab.key}
              className={`tab-btn ${activeTab === tab.key ? tab.activeClass : ''}`}
              onClick={() => setActiveTab(tab.key)}
            >
              {tab.label}
            </button>
          ))}
        </div>
      </div>

      {/* ───── TAB: ROUTES ───── */}
      {activeTab === 'ROUTES' && (
        <>
          {/* Summary stats */}
          {data && <SummaryStats data={data} />}

          {/* Filters + toggles */}
          <div style={{ padding: '10px 12px', borderBottom: '1px solid var(--color-border-dim)', flexShrink: 0 }}>
            {/* Category filter */}
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr 1fr', gap: '4px', marginBottom: '8px' }}>
              {FILTER_CATS.map(cat => (
                <button
                  key={cat}
                  className={`filter-pill ${filterCategory === cat ? 'active' : ''}`}
                  onClick={() => setFilterCategory(cat)}
                >
                  {FILTER_LABELS[cat]}
                </button>
              ))}
            </div>
            {/* Show/hide all */}
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <span style={{ fontSize: '11px', color: 'var(--color-text-muted)' }}>
                Hiển thị: <b style={{ color: 'var(--color-text-2)' }}>{visibleCount}</b> / {routeCount} xe
              </span>
              <div style={{ display: 'flex', gap: '5px' }}>
                <button className="btn btn-ghost" onClick={onShowAll}>Hiện tất cả</button>
                <button className="btn btn-ghost" onClick={onHideAll}>Ẩn tất cả</button>
              </div>
            </div>
          </div>

          {/* Route cards */}
          <div className="overflow-y-auto flex-1" style={{ padding: '10px 12px' }}>
            {loading && <div className="loading-text">⏳ Đang tính toán ma trận OSRM & tối ưu lộ trình...</div>}
            {error   && <div className="error-box">⚠️ {error}</div>}
            {!loading && !error && filteredRoutes.length === 0 && (
              <div className="empty-state">
                <span className="icon">🗺️</span>Không có tuyến nào
              </div>
            )}
            {filteredRoutes.map(route => (
              <RouteCard
                key={route.vehicle_code}
                route={route}
                isVisible={visibleVehicles.has(route.vehicle_code)}
                onToggle={() => onToggleVehicle(route.vehicle_code)}
                onFocus={onFocusRoute}
              />
            ))}
          </div>
        </>
      )}

      {/* ───── TAB: UNASSIGNED ───── */}
      {activeTab === 'UNASSIGNED' && (
        <div className="overflow-y-auto flex-1" style={{ padding: '10px 12px' }}>
          {unassigned.length === 0 ? (
            <div className="empty-state">
              <span className="icon">✅</span>
              Tất cả đơn hàng đã được tối ưu gán thành công!
            </div>
          ) : (
            unassigned.map((ord, idx) => (
              <UnassignedCard key={ord.order_code || idx} order={ord} index={idx} />
            ))
          )}
        </div>
      )}

      {/* ───── TAB: ORDERS ───── */}
      {activeTab === 'ORDERS' && (
        <div style={{ flex: 1, overflow: 'hidden', display: 'flex', flexDirection: 'column' }}>
          <OrdersPanel backend={backend} />
        </div>
      )}

      {/* ───── TAB: VEHICLES ───── */}
      {activeTab === 'VEHICLES' && (
        <div style={{ flex: 1, overflow: 'hidden', display: 'flex', flexDirection: 'column' }}>
          <VehiclesPanel backend={backend} />
        </div>
      )}

      {/* ───── TAB: DEPOTS ───── */}
      {activeTab === 'DEPOTS' && (
        <div style={{ flex: 1, overflow: 'hidden', display: 'flex', flexDirection: 'column' }}>
          <DepotsPanel backend={backend} />
        </div>
      )}

      {/* ───── TAB: RESTRICTIONS ───── */}
      {activeTab === 'RESTRICTIONS' && (
        <div style={{ flex: 1, overflow: 'hidden', display: 'flex', flexDirection: 'column' }}>
          <RestrictionsPanel backend={backend} />
        </div>
      )}
    </div>
  );
};

export default Sidebar;
