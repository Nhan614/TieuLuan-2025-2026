import React from 'react';
import { BACKENDS } from '../api/apiClient';

/**
 * Header – Top Control Bar
 * Engine switcher (Quarkus default), response time, KPI mini bar
 */
const Header = ({ backend, onBackendChange, onOptimize, loading, responseTime, stats }) => {
  return (
    <header style={{
      height: 'var(--header-height)',
      backgroundColor: 'var(--color-surface-2)',
      borderBottom: '1px solid var(--color-border)',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'space-between',
      padding: '0 20px',
      flexShrink: 0,
      zIndex: 1100,
      gap: '16px',
    }}>
      {/* Logo + Title */}
      <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
        <span style={{ fontSize: '22px' }}>🚛</span>
        <div>
          <h1 style={{ fontSize: '14px', fontWeight: '800', color: 'var(--color-primary)', letterSpacing: '0.04em' }}>
            DISPATCHER COMMAND CENTER
          </h1>
          <p style={{ fontSize: '10px', color: 'var(--color-text-muted)', marginTop: '1px' }}>
            Hệ thống Tối ưu &amp; Điều phối Lộ trình Vận tải TP.HCM
          </p>
        </div>
      </div>

      {/* Controls */}
      <div style={{ display: 'flex', alignItems: 'center', gap: '20px' }}>

        {/* Engine Switcher */}
        <div style={{
          display: 'flex', alignItems: 'center', gap: '8px',
          backgroundColor: 'var(--color-surface)',
          padding: '5px 12px',
          borderRadius: '8px',
          border: '1px solid var(--color-border)',
        }}>
          <span style={{ fontSize: '10px', color: 'var(--color-text-muted)', fontWeight: '700', letterSpacing: '0.06em' }}>ENGINE</span>
          <select
            value={backend}
            onChange={(e) => onBackendChange(e.target.value)}
            style={{
              backgroundColor: 'transparent',
              color: 'var(--color-primary)',
              border: 'none',
              fontWeight: '700',
              fontSize: '12px',
              outline: 'none',
              cursor: 'pointer',
              fontFamily: 'inherit',
            }}
          >
            {Object.entries(BACKENDS).map(([key, { label }]) => (
              <option key={key} value={key} style={{ backgroundColor: '#0f172a' }}>
                {label}
              </option>
            ))}
          </select>

          {/* Calculate Button */}
          <button
            onClick={onOptimize}
            disabled={loading}
            style={{
              backgroundColor: 'var(--color-primary)',
              color: 'white',
              border: 'none',
              borderRadius: '6px',
              padding: '4px 12px',
              fontSize: '11px',
              fontWeight: '700',
              cursor: loading ? 'not-allowed' : 'pointer',
              marginLeft: '8px',
              opacity: loading ? 0.7 : 1,
            }}
          >
            {loading ? 'Đang giải...' : '🚀 TỐI ƯU HÓA'}
          </button>

          {/* Response time indicator */}
          <div style={{
            display: 'flex', alignItems: 'center', gap: '4px',
            marginLeft: '4px',
            paddingLeft: '8px',
            borderLeft: '1px solid var(--color-border)',
          }}>
            <span style={{
              width: '6px', height: '6px', borderRadius: '50%',
              backgroundColor: loading ? 'var(--color-warning)' : 'var(--color-success)',
              animation: loading ? 'pulse-dot 1s infinite' : 'none',
              display: 'inline-block',
            }} />
            <span style={{
              fontSize: '11px', fontWeight: '700',
              color: loading ? 'var(--color-warning)' : 'var(--color-success)',
              fontVariantNumeric: 'tabular-nums',
            }}>
              {loading ? 'Đang xử lý...' : responseTime != null ? `${responseTime} ms` : '—'}
            </span>
          </div>
        </div>

        {/* KPI Mini Bar */}
        <div style={{ display: 'flex', gap: '20px', paddingLeft: '16px', borderLeft: '1px solid var(--color-border)' }}>
          <KpiItem
            label="TẢI TB"
            value={`${stats.avgWeightUtil}%`}
            color={stats.avgWeightUtil > 85 ? 'var(--color-danger)' : 'var(--color-success)'}
          />
          <KpiItem
            label="CHƯA GÁN"
            value={`${stats.unassignedCount} đơn`}
            color={stats.unassignedCount > 0 ? 'var(--color-warning)' : 'var(--color-primary)'}
          />
          <KpiItem
            label="TỔNG KM"
            value={`${stats.totalDist} km`}
            color="var(--color-text-2)"
          />
          <KpiItem
            label="THỜI GIAN"
            value={`${stats.totalDuration} phút`}
            color="var(--color-text-2)"
          />
        </div>
      </div>
    </header>
  );
};

const KpiItem = ({ label, value, color }) => (
  <div style={{ textAlign: 'right' }}>
    <div style={{ fontSize: '9px', color: 'var(--color-text-muted)', fontWeight: '700', letterSpacing: '0.06em' }}>{label}</div>
    <div style={{ fontSize: '13px', fontWeight: '800', color, fontVariantNumeric: 'tabular-nums' }}>{value}</div>
  </div>
);

export default Header;
