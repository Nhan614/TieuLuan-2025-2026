import React, { useEffect, useState } from 'react';
import { depotsApi } from '../api/apiClient';

const fmt = (min) =>
  `${String(Math.floor(min / 60)).padStart(2, '0')}:${String(min % 60).padStart(2, '0')}`;

const DepotsPanel = ({ backend }) => {
  const [depots, setDepots]   = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError]     = useState(null);

  useEffect(() => {
    setLoading(true);
    setError(null);
    depotsApi.getAll(backend)
      .then(res => setDepots(Array.isArray(res) ? res : (res?.data || [])))
      .catch(err => setError(err.message))
      .finally(() => setLoading(false));
  }, [backend]);

  return (
    <div style={{ flex: 1, overflowY: 'auto', padding: '10px 12px' }}>
      {loading && <div className="loading-text">⏳ Đang tải thông tin kho...</div>}
      {error   && <div className="error-box">⚠️ {error}</div>}
      {!loading && !error && depots.length === 0 && (
        <div className="empty-state"><span className="icon">🏢</span>Không có depot nào</div>
      )}

      {depots.map((depot) => {
        const isActive = depot.is_active === 1 || depot.is_active === true;
        return (
          <div key={depot.id} className="card fade-in" style={{
            padding: '12px',
            borderLeft: `4px solid ${isActive ? 'var(--color-danger)' : 'var(--color-text-muted)'}`,
          }}>
            {/* Header */}
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '8px' }}>
              <strong style={{ fontSize: '13px', color: 'var(--color-danger)' }}>
                🏢 {depot.code}
              </strong>
              <span style={{
                fontSize: '9px', fontWeight: '700', padding: '1px 5px', borderRadius: '3px',
                backgroundColor: isActive ? 'rgba(239,68,68,0.15)' : 'rgba(100,116,139,0.15)',
                color: isActive ? 'var(--color-danger)' : 'var(--color-text-muted)',
                border: `1px solid ${isActive ? 'rgba(239,68,68,0.3)' : 'rgba(100,116,139,0.3)'}`,
              }}>
                {isActive ? 'ACTIVE' : 'INACTIVE'}
              </span>
            </div>

            {/* Name */}
            <div style={{ fontSize: '12px', fontWeight: '600', color: 'var(--color-text)', marginBottom: '4px' }}>
              {depot.name}
            </div>

            {/* Address */}
            <div style={{ fontSize: '11px', color: 'var(--color-text-muted)', marginBottom: '8px', lineHeight: '1.4' }}>
              📍 {depot.address}
            </div>

            {/* Coords */}
            <div style={{ display: 'flex', gap: '6px', marginBottom: '6px' }}>
              <Tag label="📍 Lat" value={depot.latitude?.toFixed(5)} />
              <Tag label="Lon" value={depot.longitude?.toFixed(5)} />
            </div>

            {/* Working hours */}
            <div style={{ display: 'flex', gap: '6px' }}>
              <Tag label="🕐" value={`${fmt(depot.working_start ?? 480)} – ${fmt(depot.working_end ?? 1080)}`} />
            </div>
          </div>
        );
      })}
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

export default DepotsPanel;
