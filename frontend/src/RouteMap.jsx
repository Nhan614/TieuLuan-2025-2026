import React, { useEffect, useState, useMemo } from 'react';
import { MapContainer, TileLayer, Marker, Popup, Polyline } from 'react-leaflet';
import 'leaflet/dist/leaflet.css';
import L from 'leaflet';

// Fix Leaflet Default Icon path
delete L.Icon.Default.prototype._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png',
  iconUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png',
  shadowUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png',
});

// Icon Depot Kho
const depotIcon = new L.Icon({
  iconUrl: 'https://raw.githubusercontent.com/pointhi/leaflet-color-markers/master/img/marker-icon-2x-red.png',
  shadowUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png',
  iconSize: [28, 45],
  iconAnchor: [14, 45],
  popupAnchor: [1, -34],
  shadowSize: [41, 41]
});

// Helper tạo Icon Marker dạng HTML đính số thứ tự stop (1, 2, 3...)
const createOrderNumberedIcon = (number, color = '#2563eb') => {
  return L.divIcon({
    className: 'custom-order-marker',
    html: `
      <div style="
        background-color: ${color};
        color: white;
        width: 26px;
        height: 26px;
        border-radius: 50%;
        display: flex;
        align-items: center;
        justify-content: center;
        font-weight: 800;
        font-size: 11px;
        border: 2px solid white;
        box-shadow: 0 2px 6px rgba(0,0,0,0.4);
      ">
        ${number}
      </div>
    `,
    iconSize: [26, 26],
    iconAnchor: [13, 13]
  });
};

// Generates distinct colors per route
const generateDistinctColor = (index, total) => {
  const hue = (index * (360 / Math.max(total, 1))) % 360;
  return `hsl(${hue}, 75%, 45%)`;
};

// Helper nhận diện dòng xe & quy định lưu thông
const getVehicleCategory = (route) => {
  const rawType = typeof route.vehicle_type === 'object' 
    ? route.vehicle_type?.value 
    : route.vehicle_type;

  const typeStr = String(rawType || '').toUpperCase();

  if (typeStr.includes('MOTORBIKE') || typeStr.includes('XE MÁY')) {
    return {
      type: 'MOTORBIKE',
      label: '🛵 Xe Máy',
      accessText: 'Lưu thông 24/7 (Hàng nhẹ < 40kg)',
      badgeBg: '#1e3a8a',
      badgeColor: '#93c5fd',
      border: '#2563eb'
    };
  }
  
  if (typeStr.includes('VAN')) {
    return {
      type: 'VAN',
      label: '🚐 Xe Van',
      accessText: 'Nội đô 24/7 (Sức chứa < 500kg)',
      badgeBg: '#065f46',
      badgeColor: '#34d399',
      border: '#059669'
    };
  }

  return {
    type: 'TRUCK',
    label: '🚚 Xe Tải 1.5T',
    accessText: '⚠️ Cấm giờ cao điểm (06:00-09:00, 16:00-20:00)',
    badgeBg: '#78350f',
    badgeColor: '#fbbf24',
    border: '#d97706'
  };
};

const RouteMap = () => {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [visibleVehicles, setVisibleVehicles] = useState(new Set());
  const [backend, setBackend] = useState('quarkus');
  const [responseTime, setResponseTime] = useState(null);
  const [activeTab, setActiveTab] = useState('ROUTES'); // 'ROUTES' | 'UNASSIGNED'
  const [filterCategory, setFilterCategory] = useState('ALL');

  const fetchRoutes = async (selectedBackend) => {
    setLoading(true);
    setError(null);
    const startTime = performance.now();
    
    try {
      const port = selectedBackend === 'fastapi' ? 8000 : 8080;
      const response = await fetch(`http://localhost:${port}/api/v1/routing/optimize`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
      });

      if (!response.ok) {
        throw new Error(`HTTP Error ${response.status}: Kết nối thất bại (${selectedBackend.toUpperCase()})`);
      }

      const responseJson = await response.json();
      const endTime = performance.now();
      
      setResponseTime(Math.round(endTime - startTime));
      const result = responseJson.data || responseJson;

      if (result && result.routes) {
        const routeCount = result.routes.length;
        const initialVisible = new Set();
        
        result.routes.forEach((r, idx) => {
          r.color = generateDistinctColor(idx, routeCount);
          initialVisible.add(r.vehicle_code);
        });

        setVisibleVehicles(initialVisible);
      }

      setData(result);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchRoutes(backend);
  }, [backend]);

  const toggleVehicle = (code) => {
    setVisibleVehicles(prev => {
      const next = new Set(prev);
      next.has(code) ? next.delete(code) : next.add(code);
      return next;
    });
  };

  const showAll = () => data?.routes && setVisibleVehicles(new Set(data.routes.map(r => r.vehicle_code)));
  const hideAll = () => setVisibleVehicles(new Set());

  // Lọc tuyến đường theo dòng xe
  const filteredRoutes = useMemo(() => {
    if (!data?.routes) return [];
    if (filterCategory === 'ALL') return data.routes;
    return data.routes.filter(r => getVehicleCategory(r).type === filterCategory);
  }, [data, filterCategory]);

  // Thống kê KPIs vận tải thực tế
  const stats = useMemo(() => {
    if (!data || !data.routes) {
      return { totalDist: 0, totalDuration: 0, activeVehicles: 0, unassignedCount: 0, avgWeightUtil: 0 };
    }
    
    let dist = 0;
    let dur = 0;
    let activeCount = 0;
    let totalWeightCap = 0;
    let totalWeightUsed = 0;

    data.routes.forEach(r => {
      totalWeightCap += r.weight_capacity || r.weight_capacity_kg || 1000;
      totalWeightUsed += r.weight_used || r.demand || 0;

      if (visibleVehicles.has(r.vehicle_code)) {
        dist += r.distance || 0;
        dur += r.duration || 0;
        activeCount++;
      }
    });

    const weightUtil = totalWeightCap > 0 ? Math.round((totalWeightUsed / totalWeightCap) * 100) : 0;

    return {
      totalDist: (dist / 1000).toFixed(1),
      totalDuration: Math.round(dur / 60),
      activeVehicles: activeCount,
      unassignedCount: data.unassigned_orders?.length || data.summary?.unassigned_count || 0,
      avgWeightUtil: weightUtil
    };
  }, [data, visibleVehicles]);

  const depotPos = data?.summary?.depot_lat && data?.summary?.depot_lon
    ? [data.summary.depot_lat, data.summary.depot_lon]
    : [10.7308, 106.6985];

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100vh', width: '100vw', overflow: 'hidden', fontFamily: 'Inter, system-ui, sans-serif', backgroundColor: '#0f172a' }}>
      
      {/* 🟢 TOP BAR - CONTROL CENTER HEADER */}
      <header style={{ height: '56px', backgroundColor: '#1e293b', borderBottom: '1px solid #334155', display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '0 20px', color: '#f8fafc', zIndex: 1100 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
          <span style={{ fontSize: '20px' }}>🚛</span>
          <div>
            <h1 style={{ margin: 0, fontSize: '15px', fontWeight: '700', color: '#38bdf8' }}>DISPATCHER COMMAND CENTER</h1>
            <p style={{ margin: 0, fontSize: '11px', color: '#94a3b8' }}>Hệ thống Tối ưu & Điều phối Lộ trình Vận tải TP.HCM</p>
          </div>
        </div>

        {/* Engine Switcher */}
        <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', backgroundColor: '#0f172a', padding: '4px 10px', borderRadius: '6px', border: '1px solid #334155' }}>
            <span style={{ fontSize: '11px', color: '#94a3b8', fontWeight: '600' }}>ENGINE:</span>
            <select 
              value={backend} 
              onChange={(e) => setBackend(e.target.value)}
              style={{ backgroundColor: 'transparent', color: '#38bdf8', border: 'none', fontWeight: '700', fontSize: '12px', outline: 'none', cursor: 'pointer' }}
            >
              <option value="quarkus" style={{ backgroundColor: '#0f172a' }}>⚡ Quarkus (Port 8080)</option>
              <option value="fastapi" style={{ backgroundColor: '#0f172a' }}>🚀 FastAPI (Port 8000)</option>
            </select>
            <span style={{ fontSize: '11px', color: loading ? '#eab308' : '#4ade80', fontWeight: 'bold', marginLeft: '6px' }}>
              {loading ? 'Processing...' : `${responseTime} ms`}
            </span>
          </div>

          {/* KPIs Mini Bar */}
          <div style={{ display: 'flex', gap: '12px', borderLeft: '1px solid #334155', paddingLeft: '16px' }}>
            <div style={{ textAlign: 'right' }}>
              <div style={{ fontSize: '10px', color: '#94a3b8' }}>TẢI TRỌNG TB</div>
              <div style={{ fontSize: '12px', fontWeight: 'bold', color: stats.avgWeightUtil > 85 ? '#ef4444' : '#10b981' }}>{stats.avgWeightUtil}%</div>
            </div>
            <div style={{ textAlign: 'right' }}>
              <div style={{ fontSize: '10px', color: '#94a3b8' }}>ĐƠN CHƯA GÁN</div>
              <div style={{ fontSize: '12px', fontWeight: 'bold', color: stats.unassignedCount > 0 ? '#f59e0b' : '#38bdf8' }}>{stats.unassignedCount} đơn</div>
            </div>
          </div>
        </div>
      </header>

      {/* 🟢 WORKSPACE: LEFT PANEL + MAP & TIMELINE */}
      <div style={{ flex: 1, display: 'flex', overflow: 'hidden' }}>
        
        {/* 👈 LEFT PANEL (380px) */}
        <div style={{ width: '380px', backgroundColor: '#0f172a', borderRight: '1px solid #1e293b', display: 'flex', flexDirection: 'column', zIndex: 1000 }}>
          
          {/* TAB HEADER */}
          <div style={{ display: 'flex', borderBottom: '1px solid #1e293b', backgroundColor: '#1e293b' }}>
            <button 
              onClick={() => setActiveTab('ROUTES')}
              style={{
                flex: 1,
                padding: '12px 0',
                fontSize: '12px',
                fontWeight: '700',
                color: activeTab === 'ROUTES' ? '#38bdf8' : '#94a3b8',
                backgroundColor: activeTab === 'ROUTES' ? '#0f172a' : 'transparent',
                border: 'none',
                borderBottom: activeTab === 'ROUTES' ? '2px solid #38bdf8' : '2px solid transparent',
                cursor: 'pointer'
              }}
            >
              🚚 Danh Sách Tuyến ({data?.routes?.length || 0})
            </button>
            <button 
              onClick={() => setActiveTab('UNASSIGNED')}
              style={{
                flex: 1,
                padding: '12px 0',
                fontSize: '12px',
                fontWeight: '700',
                color: activeTab === 'UNASSIGNED' ? '#f59e0b' : '#94a3b8',
                backgroundColor: activeTab === 'UNASSIGNED' ? '#0f172a' : 'transparent',
                border: 'none',
                borderBottom: activeTab === 'UNASSIGNED' ? '2px solid #f59e0b' : '2px solid transparent',
                cursor: 'pointer'
              }}
            >
              ⚠️ Chưa Gán ({stats.unassignedCount})
            </button>
          </div>

          {/* TAB 1: DANH SÁCH TUYẾN */}
          {activeTab === 'ROUTES' && (
            <>
              {/* Category Filter & Global Toggles */}
              <div style={{ padding: '12px 14px', borderBottom: '1px solid #1e293b', backgroundColor: '#1e293b' }}>
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr 1fr', gap: '4px', marginBottom: '8px' }}>
                  {['ALL', 'MOTORBIKE', 'VAN', 'TRUCK'].map((catKey) => (
                    <button 
                      key={catKey}
                      onClick={() => setFilterCategory(catKey)} 
                      style={filterCategory === catKey ? activeFilterStyle : filterStyle}
                    >
                      {catKey === 'ALL' ? 'Tất cả' : catKey === 'MOTORBIKE' ? '🛵 Máy' : catKey === 'VAN' ? '🚐 Van' : '🚚 Tải'}
                    </button>
                  ))}
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <span style={{ fontSize: '11px', color: '#94a3b8' }}>Đang hiển thị: <b>{stats.activeVehicles}</b> xe</span>
                  <div style={{ display: 'flex', gap: '6px' }}>
                    <button onClick={showAll} style={btnStyle}>Hiện tất cả</button>
                    <button onClick={hideAll} style={btnStyle}>Ẩn tất cả</button>
                  </div>
                </div>
              </div>

              {/* Vehicle Routes List */}
              <div style={{ flex: 1, overflowY: 'auto', padding: '12px' }}>
                {loading && <div style={{ color: '#94a3b8', fontSize: '12px', padding: '12px 0' }}>⏳ Đang tính toán ma trận khoảng cách OSRM & Tối ưu lộ trình...</div>}
                {error && <div style={{ color: '#f87171', fontSize: '12px', padding: '10px', backgroundColor: '#450a0a', borderRadius: '6px' }}>⚠️ {error}</div>}
                
                {filteredRoutes.map((route) => {
                  const isVisible = visibleVehicles.has(route.vehicle_code);
                  const cat = getVehicleCategory(route);
                  const weightCap = route.weight_capacity || 1000;
                  const weightUsed = route.weight_used || route.demand || 0;
                  const weightPct = Math.min(100, Math.round((weightUsed / weightCap) * 100));

                  return (
                    <div 
                      key={route.vehicle_code}
                      onClick={() => toggleVehicle(route.vehicle_code)}
                      style={{
                        padding: '12px',
                        marginBottom: '10px',
                        backgroundColor: isVisible ? '#1e293b' : '#0f172a',
                        borderLeft: `4px solid ${route.color}`,
                        borderRadius: '6px',
                        cursor: 'pointer',
                        opacity: isVisible ? 1 : 0.45,
                        transition: 'all 0.15s ease',
                        border: '1px solid #334155'
                      }}
                    >
                      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '6px' }}>
                        <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                          <input type="checkbox" checked={isVisible} readOnly style={{ cursor: 'pointer' }} />
                          <span style={{ fontSize: '13px', fontWeight: 'bold', color: '#f8fafc' }}>{route.vehicle_code}</span>
                        </div>
                        <span style={{ backgroundColor: cat.badgeBg, color: cat.badgeColor, fontSize: '10px', fontWeight: '700', padding: '2px 6px', borderRadius: '4px', border: `1px solid ${cat.border}` }}>
                          {cat.label}
                        </span>
                      </div>

                      {/* Weight Progress Bar */}
                      <div style={{ margin: '8px 0' }}>
                        <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '10px', color: '#cbd5e1', marginBottom: '2px' }}>
                          <span>Tải trọng (Kg):</span>
                          <b>{weightUsed} / {weightCap} kg ({weightPct}%)</b>
                        </div>
                        <div style={{ width: '100%', backgroundColor: '#0f172a', height: '5px', borderRadius: '3px', overflow: 'hidden' }}>
                          <div style={{ width: `${weightPct}%`, backgroundColor: weightPct > 90 ? '#ef4444' : '#10b981', height: '100%' }} />
                        </div>
                      </div>

                      <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '11px', color: '#94a3b8', marginTop: '6px' }}>
                        <span>📍 {((route.distance || 0) / 1000).toFixed(1)} km • {Math.round((route.duration || 0) / 60)} phút</span>
                        <span style={{ color: '#38bdf8', fontWeight: 'bold' }}>{route.orders?.length || route.stops?.length || 0} đơn</span>
                      </div>
                    </div>
                  );
                })}
              </div>
            </>
          )}

          {/* TAB 2: ĐƠN CHƯA GÁN */}
          {activeTab === 'UNASSIGNED' && (
            <div style={{ flex: 1, overflowY: 'auto', padding: '12px' }}>
              {(!data?.unassigned_orders || data.unassigned_orders.length === 0) ? (
                <div style={{ color: '#4ade80', fontSize: '12px', textAlign: 'center', marginTop: '20px' }}>
                  ✓ Tất cả đơn hàng đã được tối ưu gán thành công!
                </div>
              ) : (
                data.unassigned_orders.map((ord, idx) => (
                  <div key={ord.order_code || idx} style={{ backgroundColor: '#1e293b', border: '1px solid #78350f', padding: '10px', borderRadius: '6px', marginBottom: '8px' }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '4px' }}>
                      <strong style={{ color: '#fbbf24', fontSize: '12px' }}>📦 {ord.order_code || `Đơn hàng #${idx + 1}`}</strong>
                      <span style={{ fontSize: '10px', color: '#f8fafc', backgroundColor: '#78350f', padding: '1px 5px', borderRadius: '3px' }}>{ord.demand || 0} kg</span>
                    </div>
                    <div style={{ fontSize: '11px', color: '#cbd5e1', marginBottom: '4px' }}>📍 {ord.address || 'Hồ Chí Minh'}</div>
                    <div style={{ fontSize: '10px', color: '#f87171', backgroundColor: '#450a0a', padding: '4px 6px', borderRadius: '4px', border: '1px solid #991b1b' }}>
                      ⚠️ <b>Lý do:</b> {ord.reason || 'Vượt quá tải trọng xe / Vi phạm Time Window'}
                    </div>
                  </div>
                ))
              )}
            </div>
          )}

        </div>

        {/* 👉 RIGHT AREA: MAP + GANTT TIMELINE */}
        <div style={{ flex: 1, display: 'flex', flexDirection: 'column', position: 'relative' }}>
          
          {/* MAP CONTAINER */}
          <div style={{ flex: 1, width: '100%', height: '100%' }}>
            <MapContainer center={depotPos} zoom={12} style={{ height: '100%', width: '100%' }}>
              <TileLayer
                attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
                url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
              />

              {/* Depot Marker */}
              <Marker position={depotPos} icon={depotIcon}>
                <Popup>
                  <div style={{ fontFamily: 'sans-serif', padding: '2px' }}>
                    <strong style={{ color: '#dc2626', fontSize: '14px' }}>🏢 Kho Tổng Hồ Chí Minh</strong><br/>
                    <span style={{ fontSize: '12px', color: '#475569' }}>Mã Depot: DEPOT-HCM-01</span><br/>
                    <hr style={{ margin: '6px 0', border: '0', borderTop: '1px solid #e2e8f0' }}/>
                    <b>Khung giờ hoạt động:</b> 08:00 - 18:00
                  </div>
                </Popup>
              </Marker>

              {/* Render Routes & Stops */}
              {data?.routes?.map((route, idx) => {
                if (!visibleVehicles.has(route.vehicle_code)) return null;

                const positions = route.geometry?.coordinates 
                  ? route.geometry.coordinates.map(coord => [coord[1], coord[0]])
                  : route.polyline || [];
                
                const cat = getVehicleCategory(route);
                const ordersList = route.orders || route.stops || [];

                return (
                  <React.Fragment key={route.vehicle_code || idx}>
                    {positions.length > 0 && (
                      <Polyline 
                        positions={positions} 
                        color={route.color} 
                        weight={5} 
                        opacity={0.85}
                      >
                        <Popup>
                          <div style={{ fontFamily: 'sans-serif', padding: '2px' }}>
                            <strong style={{ color: route.color, fontSize: '14px' }}>{route.vehicle_code} ({cat.label})</strong>
                            <hr style={{ margin: '6px 0', border: '0', borderTop: '1px solid #e2e8f0' }}/>
                            <div style={{ fontSize: '12px', lineHeight: '1.6' }}>
                              Tổng quãng đường: <b>{((route.distance || 0) / 1000).toFixed(2)} km</b><br/>
                              Ước tính thời gian: <b>{Math.round((route.duration || 0) / 60)} phút</b><br/>
                              Số đơn phục vụ: <b>{ordersList.length} đơn</b>
                            </div>
                          </div>
                        </Popup>
                      </Polyline>
                    )}

                    {/* Order Stop Markers */}
                    {ordersList.map((order, oIdx) => (
                      <Marker 
                        key={`${route.vehicle_code}-${order.order_code || oIdx}-${oIdx}`} 
                        position={[order.lat, order.lon]} 
                        icon={createOrderNumberedIcon(oIdx + 1, route.color)}
                      >
                        <Popup>
                          <div style={{ fontFamily: 'sans-serif', fontSize: '12px', minWidth: '180px' }}>
                            <strong style={{ color: '#1e293b' }}>📦 {order.order_code || `#${oIdx + 1}`}</strong><br/>
                            Thứ tự ghé thăm: <b style={{ color: route.color }}>Stop #{oIdx + 1}</b><br/>
                            {order.address && <><span style={{ color: '#475569' }}>📍 {order.address}</span><br/></>}
                            {order.demand != null && <>Khối lượng: <b>{order.demand} kg</b><br/></>}
                            Khung giờ hẹn: <b>{order.time_window || '08:00 - 18:00'}</b>
                          </div>
                        </Popup>
                      </Marker>
                    ))}
                  </React.Fragment>
                );
              })}
            </MapContainer>
          </div>

          {/* 🟢 GANTT / TIMELINE BAR (THỜI GIAN ĐIỀU PHỐI) */}
          <div style={{ height: '110px', backgroundColor: '#1e293b', borderTop: '1px solid #334155', padding: '10px 16px', display: 'flex', flexDirection: 'column', justifyContent: 'space-between', zIndex: 1000 }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: '11px', fontWeight: 'bold', color: '#cbd5e1' }}>
              <span>🕒 TIẾN ĐỘ VẬN HÀNH THEO KHUNG GIỜ (TIMELINE)</span>
              <div style={{ display: 'flex', gap: '40px', fontSize: '10px', color: '#94a3b8', fontFamily: 'monospace' }}>
                <span>08:00</span>
                <span>10:00</span>
                <span>12:00</span>
                <span>14:00</span>
                <span>16:00</span>
                <span>18:00</span>
              </div>
            </div>

            <div style={{ flex: 1, overflowY: 'auto', marginTop: '6px', display: 'flex', flexDirection: 'column', gap: '6px' }}>
              {data?.routes?.map((r) => {
                if (!visibleVehicles.has(r.vehicle_code)) return null;
                const durMin = Math.round((r.duration || 3600) / 60);
                const widthPct = Math.min(100, Math.max(15, (durMin / 600) * 100));

                return (
                  <div key={r.vehicle_code} style={{ display: 'flex', alignItems: 'center', gap: '10px', fontSize: '11px' }}>
                    <span style={{ width: '80px', fontWeight: 'bold', color: '#f8fafc', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>{r.vehicle_code}</span>
                    <div style={{ flex: 1, backgroundColor: '#0f172a', height: '16px', borderRadius: '4px', position: 'relative', overflow: 'hidden' }}>
                      <div 
                        style={{ 
                          position: 'absolute', 
                          top: 0, 
                          bottom: 0, 
                          left: '0%', 
                          width: `${widthPct}%`, 
                          backgroundColor: r.color, 
                          borderRadius: '4px', 
                          display: 'flex', 
                          alignItems: 'center', 
                          paddingLeft: '6px',
                          color: '#fff', 
                          fontSize: '9px', 
                          fontWeight: 'bold' 
                        }}
                      >
                        {durMin} phút ({r.orders?.length || r.stops?.length || 0} đơn)
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

        </div>

      </div>
    </div>
  );
};

// Styles Button
const btnStyle = {
  padding: '3px 8px',
  fontSize: '10px',
  cursor: 'pointer',
  backgroundColor: '#334155',
  color: '#f8fafc',
  border: 'none',
  borderRadius: '4px',
  fontWeight: '600'
};

const filterStyle = {
  padding: '4px 2px',
  fontSize: '10px',
  fontWeight: '600',
  backgroundColor: '#0f172a',
  color: '#94a3b8',
  border: '1px solid #334155',
  borderRadius: '4px',
  cursor: 'pointer',
  textAlign: 'center'
};

const activeFilterStyle = {
  ...filterStyle,
  backgroundColor: '#0284c7',
  color: '#ffffff',
  borderColor: '#38bdf8'
};

export default RouteMap;