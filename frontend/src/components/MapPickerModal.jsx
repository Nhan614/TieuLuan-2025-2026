import React, { useState, useCallback } from 'react';
import { MapContainer, TileLayer, Marker, CircleMarker, Tooltip, useMapEvents } from 'react-leaflet';
import L from 'leaflet';

// Fix default icon
delete L.Icon.Default.prototype._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-icon-2x.png',
  iconUrl:       'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-icon.png',
  shadowUrl:     'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-shadow.png',
});

const HCM_CENTER = [10.7769, 106.7009];

/** Lắng nghe click trên bản đồ */
function ClickListener({ onPick }) {
  useMapEvents({
    click(e) {
      onPick(e.latlng);
    },
  });
  return null;
}

/**
 * MapPickerModal
 * Props:
 *   onConfirm(lat, lng) – callback khi user bấm Xác nhận
 *   onClose()           – callback khi đóng modal
 *   initialLat, initialLng – tọa độ ban đầu (optional)
 *   orders – danh sách đơn hàng hiện có để hiển thị tham chiếu
 */
const MapPickerModal = ({ onConfirm, onClose, initialLat, initialLng, orders = [] }) => {
  const initPos =
    initialLat && initialLng
      ? [parseFloat(initialLat), parseFloat(initialLng)]
      : null;

  const [picked, setPicked] = useState(initPos);

  const handlePick = useCallback((latlng) => {
    setPicked([latlng.lat, latlng.lng]);
  }, []);

  const handleConfirm = () => {
    if (!picked) return;
    onConfirm(
      picked[0].toFixed(6),
      picked[1].toFixed(6),
    );
    onClose();
  };

  return (
    <div className="modal-overlay" style={{ zIndex: 9999 }}>
      <div
        className="modal-box"
        style={{ maxWidth: '680px', width: '95vw', padding: 0, overflow: 'hidden' }}
      >
        {/* Header */}
        <div className="modal-header" style={{ padding: '12px 16px' }}>
          <span className="modal-title">📍 Chọn vị trí trên bản đồ</span>
          <button className="modal-close" onClick={onClose}>✕</button>
        </div>

        {/* Hint */}
        <div style={{
          padding: '6px 16px',
          fontSize: '11px',
          color: 'var(--color-text-muted)',
          background: 'var(--color-surface)',
          borderBottom: '1px solid var(--color-border-dim)',
        }}>
          Click vào bản đồ để đánh dấu vị trí giao hàng
        </div>

        {/* Map */}
        <div style={{ height: '400px', width: '100%' }}>
          <MapContainer
            center={picked ?? HCM_CENTER}
            zoom={13}
            style={{ height: '100%', width: '100%' }}
            zoomControl={true}
          >
            <TileLayer
              url="https://mt1.google.com/vt/lyrs=m&x={x}&y={y}&z={z}"
              attribution="Google Maps"
              maxZoom={20}
            />
            <ClickListener onPick={handlePick} />

            {/* Existing orders – small grey dots for reference */}
            {orders.map((o) => {
              const lat = o.latitude;
              const lng = o.longitude;
              if (!lat || !lng) return null;
              return (
                <CircleMarker
                  key={o.id}
                  center={[lat, lng]}
                  radius={5}
                  pathOptions={{
                    color: '#6b7280',
                    fillColor: '#9ca3af',
                    fillOpacity: 0.8,
                    weight: 1,
                  }}
                >
                  <Tooltip direction="top" offset={[0, -6]} opacity={0.9}>
                    <span style={{ fontSize: '11px' }}>
                      📦 {o.code}<br />
                      {o.customer_name || o.customerName}
                    </span>
                  </Tooltip>
                </CircleMarker>
              );
            })}

            {/* Selected point – red marker */}
            {picked && <Marker position={picked} />}
          </MapContainer>
        </div>

        {/* Footer */}
        <div className="modal-footer" style={{ padding: '10px 16px' }}>
          {picked ? (
            <span style={{ fontSize: '11px', color: 'var(--color-text-2)', flex: 1 }}>
              📌 {picked[0].toFixed(6)}, {picked[1].toFixed(6)}
            </span>
          ) : (
            <span style={{ fontSize: '11px', color: 'var(--color-text-muted)', flex: 1 }}>
              Chưa chọn điểm nào
            </span>
          )}
          <button className="btn-cancel" onClick={onClose}>Huỷ</button>
          <button
            className="btn-submit"
            onClick={handleConfirm}
            disabled={!picked}
          >
            ✅ Xác nhận
          </button>
        </div>
      </div>
    </div>
  );
};

export default MapPickerModal;
