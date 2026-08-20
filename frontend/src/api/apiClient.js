/**
 * API Client – LastMile Dispatcher
 * Quarkus là backend chủ đạo (mặc định).
 *
 * Lưu ý khác biệt path giữa 2 backend:
 *   FastAPI : /api/v1/region-restrictions/   (được gạch nối)
 *   Quarkus : /api/v1/regionrestrictions     (không gạch nối, không slash cuối)
 */

export const BACKENDS = {
  quarkus: { label: '⚡ Quarkus', prefix: '/quarkus', port: 8080 },
  fastapi: { label: '🚀 FastAPI', prefix: '/fastapi', port: 8000 },
};

export const DEFAULT_BACKEND = 'quarkus';

/**
 * Fetch wrapper chính.
 * @param {string} path   - Path API, VD: /api/v1/orders/
 * @param {object} opts   - Fetch options (method, body, headers…)
 * @param {string} backend - 'quarkus' | 'fastapi'
 */
export async function apiFetch(path, opts = {}, backend = DEFAULT_BACKEND) {
  const prefix = BACKENDS[backend]?.prefix ?? BACKENDS.quarkus.prefix;
  const url = `${prefix}${path}`;

  const defaultHeaders = { 'Content-Type': 'application/json' };

  const response = await fetch(url, {
    ...opts,
    headers: { ...defaultHeaders, ...(opts.headers || {}) },
  });

  if (!response.ok) {
    let detail = `HTTP ${response.status}`;
    try {
      const errJson = await response.json();
      detail = errJson?.detail || errJson?.message || detail;
    } catch (_) { /* ignore */ }
    throw new Error(`[${backend.toUpperCase()}] ${detail}`);
  }

  return response.json();
}

// ─── Routing ───────────────────────────────────────────────
export const routingApi = {
  optimize: (backend, includeGeometry = true) =>
    apiFetch(
      `/api/v1/routing/optimize?include_geometry=${includeGeometry}`,
      { method: 'POST' },
      backend,
    ),
};

// ─── Orders ────────────────────────────────────────────────
export const ordersApi = {
  getAll: (backend = DEFAULT_BACKEND) =>
    apiFetch('/api/v1/orders/', {}, backend),

  getPending: (backend = DEFAULT_BACKEND) =>
    apiFetch('/api/v1/orders/pending', {}, backend),
};

// ─── Vehicles ──────────────────────────────────────────────
export const vehiclesApi = {
  getAll: (backend = DEFAULT_BACKEND) =>
    apiFetch('/api/v1/vehicles/', {}, backend),
};

// ─── Depots ────────────────────────────────────────────────
export const depotsApi = {
  getAll: (backend = DEFAULT_BACKEND) =>
    apiFetch('/api/v1/depots/', {}, backend),
};

// ─── Region Restrictions ───────────────────────────────────────
// Quarkus: /regionrestrictions (không dấu gạch nối)
// FastAPI: /region-restrictions/ (có dấu gạch nối)
export const restrictionsApi = {
  getAll: (backend = DEFAULT_BACKEND) => {
    const path = backend === 'quarkus'
      ? '/api/v1/regionrestrictions'
      : '/api/v1/region-restrictions/';
    return apiFetch(path, {}, backend);
  },
};
