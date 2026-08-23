import React, { useEffect, useState, useCallback } from 'react';
import { restrictionsApi } from '../api/apiClient';
import CrudModal from '../components/CrudModal';

const fmt = (min) => {
  if (min == null) return '--:--';
  return `${String(Math.floor(min / 60)).padStart(2, '0')}:${String(min % 60).padStart(2, '0')}`;
};

const timeToMin = (t) => {
  if (!t) return 0;
  const [h, m] = t.split(':').map(Number);
  return h * 60 + (m || 0);
};
const minToTime = (min) => {
  if (min == null) return '';
  return `${String(Math.floor(min / 60)).padStart(2, '0')}:${String(min % 60).padStart(2, '0')}`;
};

const extractList = (res) => Array.isArray(res) ? res : (res?.data ?? []);

const TYPE_COLORS = {
  REGION: { color: 'var(--color-warning)', bg: 'rgba(245,158,11,0.1)', border: 'rgba(245,158,11,0.3)' },
  ROAD:   { color: 'var(--color-danger)',  bg: 'rgba(239,68,68,0.1)',  border: 'rgba(239,68,68,0.3)' },
};

const EMPTY_FORM = {
  code: '', name: '', vehicle_type: 'TRUCK',
  max_gross_weight: '', start_time: '07:00', end_time: '09:00',
  geometry: '{"type":"Polygon","coordinates":[[[106.6,10.7],[106.7,10.7],[106.7,10.8],[106.6,10.8],[106.6,10.7]]]}',
  description: '',
};

const RestrictionsPanel = ({ backend }) => {
  const [items,    setItems]    = useState([]);
  const [loading,  setLoading]  = useState(true);
  const [error,    setError]    = useState(null);
  const [filter,   setFilter]   = useState('ALL');

  const [modalOpen,   setModalOpen]   = useState(false);
  const [editItem,    setEditItem]    = useState(null);
  const [form,        setForm]        = useState(EMPTY_FORM);
  const [submitting,  setSubmitting]  = useState(false);
  const [modalError,  setModalError]  = useState(null);
  const [deleteId,    setDeleteId]    = useState(null);
  const [deleting,    setDeleting]    = useState(false);

  const loadItems = useCallback(() => {
    setLoading(true);
    setError(null);
    restrictionsApi.getAll(backend)
      .then(res => setItems(extractList(res)))
      .catch(err => setError(err.message))
      .finally(() => setLoading(false));
  }, [backend]);

  useEffect(() => { loadItems(); }, [loadItems]);

  const filtered = filter === 'ALL'
    ? items
    : items.filter(r => (r.restriction_type || r.type || 'REGION') === filter);

  const openCreate = () => {
    setEditItem(null);
    setForm(EMPTY_FORM);
    setModalError(null);
    setModalOpen(true);
  };

  const openEdit = (r) => {
    const vt = r.vehicle_type ?? r.vehicleType;
    const vtKey = typeof vt === 'object' ? vt?.value : String(vt || 'TRUCK');
    setEditItem(r);
    setForm({
      code:             r.code || '',
      name:             r.name || '',
      vehicle_type:     vtKey.toUpperCase(),
      max_gross_weight: String(r.max_gross_weight ?? r.maxGrossWeight ?? ''),
      start_time:       minToTime(r.start_time ?? r.startTime),
      end_time:         minToTime(r.end_time   ?? r.endTime),
      geometry:         r.geometry || '',
      description:      r.description || '',
    });
    setModalError(null);
    setModalOpen(true);
  };

  const handleChange = (field) => (e) =>
    setForm(f => ({ ...f, [field]: e.target.value }));

  const buildPayload = () => ({
    code:             form.code.trim().toUpperCase(),
    name:             form.name.trim(),
    vehicle_type:     form.vehicle_type,
    vehicleType:      form.vehicle_type,
    max_gross_weight: parseInt(form.max_gross_weight, 10),
    maxGrossWeight:   parseInt(form.max_gross_weight, 10),
    start_time:       timeToMin(form.start_time),
    startTime:        timeToMin(form.start_time),
    end_time:         timeToMin(form.end_time),
    endTime:          timeToMin(form.end_time),
    geometry:         form.geometry.trim(),
    description:      form.description.trim() || null,
  });

  const handleSubmit = async () => {
    setModalError(null);
    if (!form.code || !form.name || !form.max_gross_weight || !form.geometry) {
      setModalError('Vui lòng điền đầy đủ các trường bắt buộc (*)');
      return;
    }
    if (timeToMin(form.end_time) <= timeToMin(form.start_time)) {
      setModalError('Giờ kết thúc phải sau giờ bắt đầu');
      return;
    }
    // basic GeoJSON check
    try { JSON.parse(form.geometry); } catch (_) {
      if (!form.geometry.toUpperCase().startsWith('POLYGON') &&
          !form.geometry.toUpperCase().startsWith('MULTIPOLYGON')) {
        setModalError('Geometry phải là GeoJSON hợp lệ hoặc WKT (POLYGON…)');
        return;
      }
    }
    setSubmitting(true);
    try {
      const payload = buildPayload();
      if (editItem) {
        await restrictionsApi.update(editItem.id, payload, backend);
      } else {
        await restrictionsApi.create(payload, backend);
      }
      setModalOpen(false);
      loadItems();
    } catch (err) {
      setModalError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  const handleDelete = async (id) => {
    setDeleting(true);
    try {
      await restrictionsApi.delete(id, backend);
      setDeleteId(null);
      loadItems();
    } catch (err) {
      setError(err.message);
    } finally {
      setDeleting(false);
    }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%', overflow: 'hidden' }}>
      {/* Filter */}
      <div style={{ padding: '10px 12px', borderBottom: '1px solid var(--color-border-dim)', flexShrink: 0 }}>
        <div style={{ display: 'flex', gap: '4px' }}>
          {['ALL', 'REGION', 'ROAD'].map(t => (
            <button key={t} className={`filter-pill ${filter === t ? 'active' : ''}`} onClick={() => setFilter(t)}>
              {t === 'ALL' ? `Tất cả (${items.length})` : t === 'REGION' ? `🗺️ Vùng` : `🛣️ Đường`}
            </button>
          ))}
        </div>
      </div>

      {/* List */}
      <div style={{ flex: 1, overflowY: 'auto', padding: '10px 12px' }}>
        <button className="btn-add" onClick={openCreate}>
          ＋ Thêm vùng hạn chế
        </button>

        {loading && <div className="loading-text">⏳ Đang tải vùng hạn chế...</div>}
        {error   && <div className="error-box">⚠️ {error}</div>}
        {!loading && !error && filtered.length === 0 && (
          <div className="empty-state"><span className="icon">🚦</span>Không có hạn chế lưu thông nào</div>
        )}

        {filtered.map((r, idx) => {
          const rType = r.restriction_type || r.type || 'REGION';
          const c     = TYPE_COLORS[rType] || TYPE_COLORS.REGION;
          const startTime = r.start_time ?? r.startTime;
          const endTime   = r.end_time   ?? r.endTime;
          const maxWeight = r.max_gross_weight ?? r.maxGrossWeight;

          let vehicles = [];
          if (Array.isArray(r.vehicle_types))          vehicles = r.vehicle_types;
          else if (Array.isArray(r.vehicle_type_list)) vehicles = r.vehicle_type_list;
          else if (r.vehicle_types && typeof r.vehicle_types === 'string') vehicles = [r.vehicle_types];
          else if (r.vehicle_type)  vehicles = [r.vehicle_type];
          else if (r.vehicleType)   vehicles = [r.vehicleType];

          return (
            <div key={r.id || idx} className="card fade-in" style={{ padding: '10px 12px', borderLeft: `4px solid ${c.color}` }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px' }}>
                <strong style={{ fontSize: '12px', color: 'var(--color-text)' }}>
                  {rType === 'REGION' ? '🗺️' : '🛣️'} {r.name || `Hạn chế #${r.id || idx + 1}`}
                </strong>
                <span style={{
                  fontSize: '9px', fontWeight: '700', padding: '2px 6px', borderRadius: '3px',
                  backgroundColor: c.bg, color: c.color, border: `1px solid ${c.border}`,
                }}>
                  {rType}
                </span>
              </div>
              <div style={{ fontSize: '11px', color: 'var(--color-text-2)', marginBottom: '5px' }}>
                ⏰ Cấm: <b>{fmt(startTime)} – {fmt(endTime)}</b>
              </div>
              {vehicles.length > 0 && (
                <div style={{ display: 'flex', gap: '4px', flexWrap: 'wrap', marginBottom: '4px' }}>
                  <span style={{ fontSize: '10px', color: 'var(--color-text-muted)' }}>Xe bị cấm:</span>
                  {vehicles.map(vt => (
                    <span key={vt} style={{
                      fontSize: '10px', padding: '1px 6px', borderRadius: '3px',
                      backgroundColor: 'rgba(239,68,68,0.12)', color: 'var(--color-danger)',
                      border: '1px solid rgba(239,68,68,0.25)', fontWeight: '600',
                    }}>
                      {vt}
                    </span>
                  ))}
                </div>
              )}
              {maxWeight != null && (
                <div style={{ fontSize: '10px', color: 'var(--color-text-muted)' }}>
                  ⚖️ Áp dụng xe ≥ {maxWeight} kg tổng trọng
                </div>
              )}
              <div className="crud-actions">
                <button className="btn-edit" onClick={() => openEdit(r)}>✏️ Sửa</button>
                <button className="btn-delete" onClick={() => setDeleteId(r.id)}>🗑 Xóa</button>
              </div>
            </div>
          );
        })}
      </div>

      {/* Create / Edit Modal */}
      {modalOpen && (
        <CrudModal
          title={editItem ? `✏️ Sửa: ${editItem.name}` : '➕ Thêm vùng hạn chế'}
          onClose={() => setModalOpen(false)}
          onSubmit={handleSubmit}
          submitLabel={editItem ? 'Cập nhật' : 'Tạo hạn chế'}
          loading={submitting}
          error={modalError}
        >
          <div className="form-grid">
            <div className="form-section-title">Thông tin hạn chế</div>

            <div className="form-group">
              <label className="form-label">Mã <span className="required">*</span></label>
              <input className="form-input" value={form.code} onChange={handleChange('code')}
                     placeholder="VD: RR-Q1-001" disabled={!!editItem} />
            </div>
            <div className="form-group">
              <label className="form-label">Loại xe bị cấm <span className="required">*</span></label>
              <select className="form-select" value={form.vehicle_type} onChange={handleChange('vehicle_type')}>
                <option value="MOTORBIKE">🛵 Xe Máy</option>
                <option value="VAN">🚐 Xe Van</option>
                <option value="TRUCK">🚚 Xe Tải</option>
              </select>
            </div>
            <div className="form-group span-2">
              <label className="form-label">Tên khu vực <span className="required">*</span></label>
              <input className="form-input" value={form.name} onChange={handleChange('name')}
                     placeholder="VD: Cấm tải Q1 giờ cao điểm" />
            </div>
            <div className="form-group">
              <label className="form-label">Trọng tải tối đa bị cấm (kg) <span className="required">*</span></label>
              <input className="form-input" type="number" min="1" value={form.max_gross_weight}
                     onChange={handleChange('max_gross_weight')} placeholder="3500" />
            </div>

            <div className="form-section-title">Khung giờ cấm</div>

            <div className="form-group">
              <label className="form-label">Từ giờ <span className="required">*</span></label>
              <input className="form-input" type="time" value={form.start_time}
                     onChange={handleChange('start_time')} />
            </div>
            <div className="form-group">
              <label className="form-label">Đến giờ <span className="required">*</span></label>
              <input className="form-input" type="time" value={form.end_time}
                     onChange={handleChange('end_time')} />
            </div>

            <div className="form-section-title">Vùng địa lý (GeoJSON)</div>

            <div className="form-group span-2">
              <label className="form-label">Geometry <span className="required">*</span></label>
              <textarea className="form-textarea" value={form.geometry} onChange={handleChange('geometry')}
                        rows={4} style={{ fontFamily: 'monospace', fontSize: '11px' }}
                        placeholder={'{"type":"Polygon","coordinates":[[[106.6,10.7],...]]}'} />
              <span className="form-hint">Nhập GeoJSON Polygon hoặc WKT POLYGON(…)</span>
            </div>

            <div className="form-group span-2">
              <label className="form-label">Mô tả</label>
              <textarea className="form-textarea" value={form.description} onChange={handleChange('description')}
                        rows={2} placeholder="Mô tả chi tiết..." />
            </div>
          </div>
        </CrudModal>
      )}

      {/* Delete Confirm */}
      {deleteId != null && (
        <div className="modal-overlay">
          <div className="modal-box" style={{ maxWidth: '360px' }}>
            <div className="modal-header">
              <span className="modal-title">🗑 Xác nhận xóa</span>
              <button className="modal-close" onClick={() => setDeleteId(null)}>✕</button>
            </div>
            <div className="modal-body">
              <p style={{ fontSize: '13px', color: 'var(--color-text-2)', lineHeight: '1.6' }}>
                Bạn có chắc muốn xóa vùng hạn chế này?
                Hành động <b style={{ color: 'var(--color-danger)' }}>không thể hoàn tác</b>.
              </p>
            </div>
            <div className="modal-footer">
              <button className="btn-cancel" onClick={() => setDeleteId(null)} disabled={deleting}>Huỷ</button>
              <button
                className="btn-submit"
                style={{ background: 'var(--color-danger)' }}
                onClick={() => handleDelete(deleteId)}
                disabled={deleting}
              >
                {deleting ? <><span className="submit-spinner" /> Đang xóa...</> : '🗑 Xóa'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default RestrictionsPanel;
