import React from 'react';
import L from 'leaflet';
import { MapContainer, TileLayer, Marker, Popup, Polyline, Polygon, useMap } from 'react-leaflet';
import 'leaflet/dist/leaflet.css';

// Fix Leaflet default icon
delete L.Icon.Default.prototype._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png',
  iconUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png',
  shadowUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png',
});

// Depot icon (red)
const depotIcon = new L.Icon({
  iconUrl: 'https://raw.githubusercontent.com/pointhi/leaflet-color-markers/master/img/marker-icon-2x-red.png',
  shadowUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png',
  iconSize: [25, 41], iconAnchor: [12, 41], popupAnchor: [1, -34], shadowSize: [41, 41],
});

// Numbered stop icon
const createStopIcon = (number, color = '#2563eb') =>
  L.divIcon({
    className: '',
    html: `<div style="
      background:${color};color:#fff;
      width:24px;height:24px;border-radius:50%;
      display:flex;align-items:center;justify-content:center;
      font-weight:800;font-size:10px;
      border:2px solid rgba(255,255,255,0.85);
      box-shadow:0 2px 8px rgba(0,0,0,0.5);
      font-family:Inter,sans-serif;
    ">${number}</div>`,
    iconSize: [24, 24],
    iconAnchor: [12, 12],
  });

import { restrictionsApi } from '../api/apiClient';

/**
 * Helper component: fly bản đồ đến một vị trí khi focusTarget thay đổi.
 */
const FlyController = ({ focusTarget }) => {
  const map = useMap();
  React.useEffect(() => {
    if (!focusTarget) return;
    map.flyTo(focusTarget.center, focusTarget.zoom ?? 14, { animate: true, duration: 0.8 });
  }, [focusTarget, map]);
  return null;
};

/**
 * MapView – bản đồ chính với depot, routes, stops, và đường cấm
 */
const MapView = ({ data, visibleVehicles, focusTarget }) => {
  const [restrictions, setRestrictions] = React.useState([]);

  React.useEffect(() => {
    // Luôn fetch restrictions từ backend (mặc định lấy backend đang active)
    restrictionsApi.getAll()
      .then(res => {
        const items = Array.isArray(res) ? res : (res?.data || []);
        setRestrictions(items);
      })
      .catch(console.error);
  }, []);

  const depotPos = data?.summary?.depot_lat && data?.summary?.depot_lon
    ? [data.summary.depot_lat, data.summary.depot_lon]
    : [10.7308, 106.6985];

  return (
    <div style={{ flex: 1, width: '100%', minHeight: 0 }}>
      <MapContainer
        center={depotPos}
        zoom={12}
        style={{ height: '100%', width: '100%' }}
        preferCanvas
      >
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />

        <FlyController focusTarget={focusTarget} />

        {/* Depot marker */}
        <Marker position={depotPos} icon={depotIcon}>
          <Popup>
            <div style={{ fontFamily: 'Inter,sans-serif', minWidth: '160px' }}>
              <strong style={{ color: '#dc2626', fontSize: '13px' }}>🏢 {data?.summary?.depot || 'Kho Tổng HCM'}</strong>
              <hr style={{ margin: '6px 0', border: '0', borderTop: '1px solid #e2e8f0' }} />
              <div style={{ fontSize: '11px', color: '#475569', lineHeight: '1.6' }}>
                <b>Khung giờ:</b> 08:00 – 18:00<br />
                <b>Vĩ độ:</b> {depotPos[0].toFixed(5)}<br />
                <b>Kinh độ:</b> {depotPos[1].toFixed(5)}
              </div>
            </div>
          </Popup>
        </Marker>

        {/* Routes */}
        {data?.routes?.map((route, idx) => {
          if (!visibleVehicles.has(route.vehicle_code)) return null;

          const positions = route.geometry?.coordinates
            ? route.geometry.coordinates.map(c => [c[1], c[0]])
            : route.polyline || [];

          const orders = route.orders || route.stops || [];

          return (
            <React.Fragment key={route.vehicle_code || idx}>
              {/* Route polyline */}
              {positions.length > 1 && (
                <Polyline positions={positions} color={route.color} weight={5} opacity={0.85}>
                  <Popup>
                    <div style={{ fontFamily: 'Inter,sans-serif', minWidth: '180px' }}>
                      <strong style={{ color: route.color, fontSize: '13px' }}>
                        {route.vehicle_code}
                      </strong>
                      <hr style={{ margin: '6px 0', border: '0', borderTop: '1px solid #e2e8f0' }} />
                      <div style={{ fontSize: '11px', color: '#334155', lineHeight: '1.8' }}>
                        📏 Quãng đường: <b>{((route.distance || 0) / 1000).toFixed(2)} km</b><br />
                        ⏱ Thời gian: <b>{Math.round((route.duration || 0) / 60)} phút</b><br />
                        📦 Số đơn: <b>{orders.length}</b>
                      </div>
                    </div>
                  </Popup>
                </Polyline>
              )}

              {/* Stop markers */}
              {orders.map((order, oIdx) => (
                <Marker
                  key={`${route.vehicle_code}-${order.order_code || oIdx}`}
                  position={[order.lat, order.lon]}
                  icon={createStopIcon(oIdx + 1, route.color)}
                >
                  <Popup>
                    <div style={{ fontFamily: 'Inter,sans-serif', fontSize: '12px', minWidth: '190px' }}>
                      <strong style={{ color: '#1e293b' }}>📦 {order.order_code || `#${oIdx + 1}`}</strong>
                      <div style={{ marginTop: '4px', fontSize: '11px', color: '#475569' }}>
                        Stop <b style={{ color: route.color }}>#{oIdx + 1}</b>
                      </div>
                      <hr style={{ margin: '6px 0', border: '0', borderTop: '1px solid #e2e8f0' }} />
                      <div style={{ fontSize: '11px', color: '#334155', lineHeight: '1.7' }}>
                        {order.address && <div>📍 {order.address}</div>}
                        {order.customer_name && <div>👤 {order.customer_name}</div>}
                        {order.demand != null && <div>⚖️ {order.demand} kg</div>}
                        <div>🕐 {order.time_window || '08:00 – 18:00'}</div>
                      </div>
                    </div>
                  </Popup>
                </Marker>
              ))}
            </React.Fragment>
          );
        })}

        {/* Cấm đường / Vùng cấm */}
        {restrictions.map((r, idx) => {
          if (!r.geometry) return null;
          try {
            const geo = typeof r.geometry === 'string' ? JSON.parse(r.geometry) : r.geometry;
            if (!geo.coordinates) return null;
            
            // GeoJSON: [lon, lat] -> Leaflet: [lat, lon]
            const rType = r.restriction_type || r.type || 'REGION';
            const isRoad = rType === 'ROAD';
            const color = isRoad ? '#ef4444' : '#f59e0b';
            
            if (geo.type === 'LineString') {
              const pos = geo.coordinates.map(c => [c[1], c[0]]);
              return (
                <React.Fragment key={`res-${r.id || idx}`}>
                  {/* Glow / Border Effect */}
                  <Polyline positions={pos} color="#000000" weight={10} opacity={0.5} />
                  {/* Core Line */}
                  <Polyline positions={pos} color={color} weight={6} dashArray={isRoad ? "8, 8" : ""} opacity={1}>
                    <Popup>
                      <div style={{ fontFamily: 'Inter,sans-serif' }}>
                        <strong style={{ color }}>{isRoad ? '🛣️' : '🗺️'} {r.name}</strong>
                        <div style={{ fontSize: '11px', marginTop: '4px' }}>{r.description || 'Khu vực hạn chế'}</div>
                      </div>
                    </Popup>
                  </Polyline>
                </React.Fragment>
              );
            } else if (geo.type === 'Polygon') {
              // GeoJSON polygon coordinates are nested: [[[lon, lat], ...]]
              const pos = geo.coordinates[0].map(c => [c[1], c[0]]);
              return (
                <Polygon key={`res-${r.id || idx}`} positions={pos} color={color} weight={2} fillColor={color} fillOpacity={0.3}>
                  <Popup>
                    <div style={{ fontFamily: 'Inter,sans-serif' }}>
                      <strong style={{ color }}>🗺️ {r.name}</strong>
                      <div style={{ fontSize: '11px', marginTop: '4px' }}>{r.description || 'Khu vực cấm/hạn chế'}</div>
                    </div>
                  </Popup>
                </Polygon>
              );
            }
          } catch (e) {
            console.warn("Invalid restriction geometry", e);
          }
          return null;
        })}
      </MapContainer>
    </div>
  );
};

export default MapView;
