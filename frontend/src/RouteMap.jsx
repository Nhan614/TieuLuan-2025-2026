import React, { useEffect, useState, useMemo, useCallback } from 'react';
import { routingApi, DEFAULT_BACKEND } from './api/apiClient';
import Header  from './components/Header';
import Sidebar from './components/Sidebar';
import MapView from './components/MapView';
import Timeline from './components/Timeline';

/** Màu sắc phân biệt cho từng tuyến */
const generateDistinctColor = (index, total) => {
  const hue = (index * (360 / Math.max(total, 1))) % 360;
  return `hsl(${hue}, 78%, 48%)`;
};

const RouteMap = () => {
  // ─── State ───────────────────────────────────────────────
  const [data,            setData]            = useState(null);
  const [loading,         setLoading]         = useState(false);
  const [error,           setError]           = useState(null);
  const [backend,         setBackend]         = useState(DEFAULT_BACKEND);  // 'quarkus' mặc định
  const [responseTime,    setResponseTime]    = useState(null);
  const [visibleVehicles, setVisibleVehicles] = useState(new Set());
  const [focusTarget,     setFocusTarget]     = useState(null);             // {center, zoom}

  // ─── Fetch optimize ──────────────────────────────────────
  const fetchRoutes = useCallback(async (selectedBackend) => {
    setLoading(true);
    setError(null);
    setData(null);

    const t0 = performance.now();
    try {
      const res    = await routingApi.optimize(selectedBackend);
      const result = res?.data || res;
      const elapsed = Math.round(performance.now() - t0);
      setResponseTime(elapsed);

      if (result?.routes) {
        const total = result.routes.length;
        const visible = new Set();
        result.routes.forEach((r, idx) => {
          r.color = generateDistinctColor(idx, total);
          visible.add(r.vehicle_code);
        });
        setVisibleVehicles(visible);
      }

      setData(result);
    } catch (err) {
      setError(err.message);
      setResponseTime(null);
    } finally {
      setLoading(false);
    }
  }, []);

  const handleOptimize = useCallback(() => {
    fetchRoutes(backend);
  }, [backend, fetchRoutes]);

  // Remove auto-fetch on mount:
  // useEffect(() => { fetchRoutes(backend); }, [backend, fetchRoutes]);

  // ─── Vehicle visibility ───────────────────────────────────
  const toggleVehicle = useCallback((code) => {
    setVisibleVehicles(prev => {
      const next = new Set(prev);
      next.has(code) ? next.delete(code) : next.add(code);
      return next;
    });
  }, []);

  const showAll = useCallback(() => {
    if (data?.routes) setVisibleVehicles(new Set(data.routes.map(r => r.vehicle_code)));
  }, [data]);

  const hideAll = useCallback(() => setVisibleVehicles(new Set()), []);

  // ─── Stats (KPI header) ───────────────────────────────────
  const stats = useMemo(() => {
    if (!data?.routes) return { totalDist: 0, totalDuration: 0, activeVehicles: 0, unassignedCount: 0, avgWeightUtil: 0 };

    let dist = 0, dur = 0, active = 0, wCap = 0, wUsed = 0;

    data.routes.forEach(r => {
      wCap  += r.weight_capacity || 1000;
      wUsed += r.weight_used || r.demand || 0;
      if (visibleVehicles.has(r.vehicle_code)) {
        dist += r.distance || 0;
        dur  += r.duration || 0;
        active++;
      }
    });

    return {
      totalDist:      (dist / 1000).toFixed(1),
      totalDuration:  Math.round(dur / 60),
      activeVehicles: active,
      unassignedCount: data.unassigned_orders?.length || data.summary?.unassigned_count || 0,
      avgWeightUtil:  wCap > 0 ? Math.round((wUsed / wCap) * 100) : 0,
    };
  }, [data, visibleVehicles]);

  // ─── Render ───────────────────────────────────────────────
  return (
    <div style={{
      display: 'flex', flexDirection: 'column',
      height: '100vh', width: '100vw',
      overflow: 'hidden',
      backgroundColor: 'var(--color-bg)',
    }}>
      {/* Top bar */}
      <Header
        backend={backend}
        onBackendChange={setBackend}
        onOptimize={handleOptimize}
        loading={loading}
        responseTime={responseTime}
        stats={stats}
      />

      {/* Main workspace */}
      <div style={{ flex: 1, display: 'flex', overflow: 'hidden', minHeight: 0 }}>

        {/* Left sidebar */}
        <Sidebar
          data={data}
          loading={loading}
          error={error}
          visibleVehicles={visibleVehicles}
          onToggleVehicle={toggleVehicle}
          onShowAll={showAll}
          onHideAll={hideAll}
          onFocusRoute={setFocusTarget}
          backend={backend}
          unassignedCount={stats.unassignedCount}
        />

        {/* Right: Map + Timeline */}
        <div style={{ flex: 1, display: 'flex', flexDirection: 'column', minHeight: 0, minWidth: 0 }}>
          <MapView
            data={data}
            visibleVehicles={visibleVehicles}
            focusTarget={focusTarget}
          />
          <Timeline
            data={data}
            visibleVehicles={visibleVehicles}
          />
        </div>
      </div>
    </div>
  );
};

export default RouteMap;