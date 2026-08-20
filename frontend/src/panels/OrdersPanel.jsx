import React, { useEffect, useState } from 'react';
import { ordersApi } from '../api/apiClient';

const STATUS_LABEL = {
  PENDING:    '⏳ Chờ',
  ASSIGNED:   '✅ Đã gán',
  DELIVERING: '🚚 Đang giao',
  COMPLETED:  '✔ Hoàn thành',
  CANCELLED:  '✖ Huỷ',
};

const OrdersPanel = ({ backend }) => {
  const [orders, setOrders]   = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError]     = useState(null);
  const [filter, setFilter]   = useState('ALL');

  useEffect(() => {
    setLoading(true);
    setError(null);
    ordersApi.getAll(backend)
      .then(res => setOrders(Array.isArray(res) ? res : (res?.data || [])))
      .catch(err => setError(err.message))
      .finally(() => setLoading(false));
  }, [backend]);

  const statuses = ['ALL', 'PENDING', 'ASSIGNED', 'DELIVERING', 'COMPLETED', 'CANCELLED'];

  const filtered = filter === 'ALL'
    ? orders
    : orders.filter(o => o.status === filter);

  const countByStatus = (s) => orders.filter(o => o.status === s).length;

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%', overflow: 'hidden' }}>
      {/* Filter bar */}
      <div style={{ padding: '10px 12px', borderBottom: '1px solid var(--color-border-dim)', flexShrink: 0 }}>
        <div style={{ display: 'flex', gap: '4px', flexWrap: 'wrap' }}>
          {statuses.map(s => (
            <button
              key={s}
              className={`filter-pill ${filter === s ? 'active' : ''}`}
              onClick={() => setFilter(s)}
            >
              {s === 'ALL' ? `Tất cả (${orders.length})` : `${STATUS_LABEL[s]} (${countByStatus(s)})`}
            </button>
          ))}
        </div>
      </div>

      {/* List */}
      <div style={{ flex: 1, overflowY: 'auto', padding: '10px 12px' }}>
        {loading && <div className="loading-text">⏳ Đang tải danh sách đơn hàng...</div>}
        {error   && <div className="error-box">⚠️ {error}</div>}
        {!loading && !error && filtered.length === 0 && (
          <div className="empty-state"><span className="icon">📦</span>Không có đơn hàng nào</div>
        )}

        {filtered.map((order) => {
          const twStart = order.time_window_start != null
            ? `${String(Math.floor(order.time_window_start / 60)).padStart(2,'0')}:${String(order.time_window_start % 60).padStart(2,'0')}`
            : '--:--';
          const twEnd = order.time_window_end != null
            ? `${String(Math.floor(order.time_window_end / 60)).padStart(2,'0')}:${String(order.time_window_end % 60).padStart(2,'0')}`
            : '--:--';

          return (
            <div key={order.id} className="card fade-in" style={{ padding: '10px 12px' }}>
              {/* Header */}
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '5px' }}>
                <span style={{ fontSize: '12px', fontWeight: '700', color: 'var(--color-text)' }}>
                  📦 {order.code}
                </span>
                <span className={`badge badge-${order.status}`}>
                  {STATUS_LABEL[order.status] || order.status}
                </span>
              </div>

              {/* Customer */}
              <div style={{ fontSize: '11px', color: 'var(--color-text-2)', marginBottom: '3px' }}>
                👤 {order.customer_name}
                {order.customer_phone && <span style={{ color: 'var(--color-text-muted)' }}> · {order.customer_phone}</span>}
              </div>

              {/* Address */}
              <div style={{ fontSize: '11px', color: 'var(--color-text-muted)', marginBottom: '5px', lineHeight: '1.4' }}>
                📍 {order.address}
              </div>

              {/* Metrics */}
              <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
                <Tag label="⚖️" value={`${order.demand} kg`} />
                {order.volume  != null && <Tag label="📦" value={`${order.volume} m³`} />}
                <Tag label="🕐" value={`${twStart} – ${twEnd}`} />
                {order.priority > 1 && <Tag label="⭐" value={`P${order.priority}`} color="var(--color-warning)" />}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};

const Tag = ({ label, value, color }) => (
  <span style={{
    display: 'inline-flex', alignItems: 'center', gap: '3px',
    fontSize: '10px', color: color || 'var(--color-text-2)',
    backgroundColor: 'var(--color-surface)',
    border: '1px solid var(--color-border-dim)',
    padding: '2px 6px', borderRadius: '4px',
  }}>
    {label} {value}
  </span>
);

export default OrdersPanel;
