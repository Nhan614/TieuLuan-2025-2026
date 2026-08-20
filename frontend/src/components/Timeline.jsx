import React, { useMemo } from 'react';

/**
 * Timeline – Gantt bar theo khung giờ thực tế 08:00 – 18:00
 *
 * Mỗi xe được vẽ một thanh bắt đầu từ working_start (hoặc 08:00) với
 * độ rộng tỉ lệ với duration, đặt đúng vị trí trong khung 08:00–18:00.
 */

// Khung hiển thị: 08:00 (480 phút) → 18:00 (1080 phút)
const WINDOW_START = 480;
const WINDOW_END   = 1080;
const WINDOW_SPAN  = WINDOW_END - WINDOW_START; // 600 phút

const HOUR_MARKS = ['08:00', '10:00', '12:00', '14:00', '16:00', '18:00'];

const Timeline = ({ data, visibleVehicles }) => {
  const rows = useMemo(() => {
    if (!data?.routes) return [];
    return data.routes.filter(r => visibleVehicles.has(r.vehicle_code));
  }, [data, visibleVehicles]);

  return (
    <div style={{
      height: 'var(--timeline-height)',
      backgroundColor: 'var(--color-surface-2)',
      borderTop: '1px solid var(--color-border-dim)',
      display: 'flex',
      flexDirection: 'column',
      padding: '8px 16px',
      flexShrink: 0,
      zIndex: 1000,
    }}>
      {/* Header row */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px' }}>
        <span style={{ fontSize: '10px', fontWeight: '700', color: 'var(--color-text-2)', letterSpacing: '0.05em' }}>
          🕒 TIẾN ĐỘ VẬN HÀNH (08:00 – 18:00)
        </span>
        <div style={{ display: 'flex', gap: '0' }}>
          {HOUR_MARKS.map((h) => (
            <span key={h} style={{
              width: '52px', textAlign: 'right',
              fontSize: '9px', color: 'var(--color-text-muted)',
              fontFamily: 'monospace',
            }}>{h}</span>
          ))}
        </div>
      </div>

      {/* Route rows */}
      <div style={{ flex: 1, overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '5px' }}>
        {rows.length === 0 && (
          <div style={{ fontSize: '11px', color: 'var(--color-text-muted)', textAlign: 'center', paddingTop: '8px' }}>
            Chưa có tuyến hiển thị
          </div>
        )}
        {rows.map((r) => {
          const durMin     = Math.round((r.duration || 3600) / 60);
          // offset bắt đầu từ working_start (hoặc 08:00 nếu không có)
          const startMin   = Math.max(WINDOW_START, r.working_start ?? WINDOW_START);
          const offsetPct  = Math.max(0, Math.min(100, ((startMin - WINDOW_START) / WINDOW_SPAN) * 100));
          const widthPct   = Math.min(100 - offsetPct, Math.max(8, (durMin / WINDOW_SPAN) * 100));
          const orders     = r.orders || r.stops || [];

          return (
            <div key={r.vehicle_code} style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              {/* Label */}
              <span style={{
                width: '72px', fontSize: '10px', fontWeight: '700',
                color: 'var(--color-text)', whiteSpace: 'nowrap',
                overflow: 'hidden', textOverflow: 'ellipsis',
              }}>
                {r.vehicle_code}
              </span>

              {/* Track */}
              <div style={{
                flex: 1,
                backgroundColor: 'var(--color-surface)',
                height: '18px', borderRadius: '4px',
                position: 'relative', overflow: 'hidden',
              }}>
                {/* Grid lines */}
                {[1, 2, 3, 4, 5].map((i) => (
                  <div key={i} style={{
                    position: 'absolute', top: 0, bottom: 0,
                    left: `${(i / 5) * 100}%`,
                    width: '1px',
                    backgroundColor: 'rgba(255,255,255,0.05)',
                  }} />
                ))}

                {/* Bar */}
                <div style={{
                  position: 'absolute', top: '2px', bottom: '2px',
                  left: `${offsetPct}%`,
                  width: `${widthPct}%`,
                  backgroundColor: r.color,
                  borderRadius: '3px',
                  display: 'flex', alignItems: 'center',
                  paddingLeft: '6px',
                  boxShadow: `0 0 8px ${r.color}55`,
                }}>
                  <span style={{ fontSize: '9px', fontWeight: '700', color: '#fff', whiteSpace: 'nowrap' }}>
                    {durMin}ph · {orders.length} đơn
                  </span>
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};

export default Timeline;
