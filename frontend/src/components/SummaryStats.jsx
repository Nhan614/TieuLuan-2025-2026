import React from 'react';

/**
 * SummaryStats – Panel thống kê đầy đủ từ API response
 * Hiển thị: benchmark, summary từ backend
 */

const Stat = ({ label, value, color, sub, title }) => (
  <div
    title={title}
    style={{
      flex: 1,
      minWidth: '70px',
      backgroundColor: 'var(--color-surface)',
      borderRadius: '8px',
      padding: '7px 8px',
      border: '1px solid var(--color-border-dim)',
      textAlign: 'center',
      cursor: title ? 'help' : 'default',
    }}>
    <div style={{ fontSize: '8px', color: 'var(--color-text-muted)', fontWeight: '700', letterSpacing: '0.05em', marginBottom: '3px' }}>
      {label}
    </div>
    <div style={{ fontSize: '15px', fontWeight: '800', color: color || 'var(--color-text)', fontVariantNumeric: 'tabular-nums' }}>
      {value}
    </div>
    {sub && <div style={{ fontSize: '8px', color: 'var(--color-text-muted)', marginTop: '2px' }}>{sub}</div>}
  </div>
);

const SummaryStats = ({ data }) => {
  if (!data) return null;

  const { summary = {}, benchmark = {} } = data;
  const routes = data.routes || [];

  const totalDist = routes.reduce((s, r) => s + (r.distance || 0), 0);
  const totalDur  = routes.reduce((s, r) => s + (r.duration || 0), 0);
  const totalOrders = routes.reduce((s, r) => s + (r.orders?.length || r.stops?.length || 0), 0);

  return (
    <div style={{ padding: '10px 12px', borderBottom: '1px solid var(--color-border-dim)', flexShrink: 0 }}>
      {/* Benchmark info */}
      <div style={{
        display: 'flex', justifyContent: 'space-between', alignItems: 'center',
        marginBottom: '8px', fontSize: '10px',
      }}>
        <span style={{ color: 'var(--color-text-muted)' }}>
          {benchmark.framework && (
            <>⚙️ <b style={{ color: 'var(--color-text-2)' }}>{benchmark.framework}</b> · {benchmark.algorithm || 'OR-Tools'}</>
          )}
        </span>
        {benchmark.execution_time_ms != null && (
          <span style={{
            color: 'var(--color-success)', fontWeight: '700',
            backgroundColor: 'rgba(16,185,129,0.1)',
            border: '1px solid rgba(16,185,129,0.2)',
            padding: '1px 6px', borderRadius: '4px',
          }}>
            ⚡ {benchmark.execution_time_ms} ms
          </span>
        )}
      </div>

      {/* Stats grid */}
      <div style={{ display: 'flex', gap: '6px', flexWrap: 'wrap' }}>
        <Stat label="XE" value={summary.vehicle_count ?? routes.length} color="var(--color-primary)" />
        <Stat label="ĐƠN" value={summary.order_count ?? totalOrders} color="var(--color-text)" />
        <Stat
          label="CHƯA GÁN"
          value={summary.unassigned_count ?? 0}
          color={summary.unassigned_count > 0 ? 'var(--color-warning)' : 'var(--color-success)'}
        />
        <Stat label="TỔNG KM" value={`${(totalDist / 1000).toFixed(1)}`} sub="km" color="var(--color-text-2)" />
        <Stat
          label="QUY TẮC CẤM"
          value={summary.restriction_count ?? 0}
          sub="rules"
          color={summary.restriction_count > 0 ? 'var(--color-text-2)' : 'var(--color-text-muted)'}
        />
        <Stat
          label="ARC BỊ CẤM"
          value={summary.restrictions_applied ?? 0}
          sub="applied"
          color={summary.restrictions_applied > 0 ? 'var(--color-warning)' : 'var(--color-success)'}
          title={summary.restrictions_applied === 0 ? '✓ Không có tuyến nào vi phạm đường cấm' : '⚠ Có tuyến bị ảnh hưởng'}
        />
      </div>
    </div>
  );
};

export default SummaryStats;
