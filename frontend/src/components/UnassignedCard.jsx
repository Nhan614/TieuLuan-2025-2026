import React from 'react';

/**
 * UnassignedCard – card đơn chưa được gán xe
 */
const UnassignedCard = ({ order, index }) => {
  const orderCode = order.order_code || `Đơn #${index + 1}`;
  const reason    = order.reason || 'Vượt quá tải trọng / Vi phạm Time Window';

  return (
    <div className="card fade-in" style={{ borderLeft: '4px solid var(--color-warning)' }}>
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px' }}>
        <strong style={{ color: 'var(--color-warning)', fontSize: '12px' }}>📦 {orderCode}</strong>
        {order.demand != null && (
          <span style={{
            fontSize: '10px', color: 'var(--color-text-2)',
            backgroundColor: 'var(--badge-truck-bg)',
            border: '1px solid var(--badge-truck-border)',
            padding: '1px 6px', borderRadius: '3px',
          }}>
            {order.demand} kg
          </span>
        )}
      </div>

      {/* Address */}
      {order.address && (
        <div style={{ fontSize: '11px', color: 'var(--color-text-2)', marginBottom: '6px' }}>
          📍 {order.address}
        </div>
      )}

      {/* Reason */}
      <div style={{
        fontSize: '10px',
        color: '#f87171',
        backgroundColor: '#450a0a',
        border: '1px solid #991b1b',
        padding: '5px 8px',
        borderRadius: '4px',
        lineHeight: '1.5',
      }}>
        ⚠️ <b>Lý do:</b> {reason}
      </div>
    </div>
  );
};

export default UnassignedCard;
