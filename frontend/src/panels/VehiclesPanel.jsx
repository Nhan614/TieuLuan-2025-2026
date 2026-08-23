import React, { useEffect, useState, useCallback } from 'react';
import { vehiclesApi, depotsApi } from '../api/apiClient';
import CrudModal from '../components/CrudModal';

const TYPE_META = {
  MOTORBIKE: { label: '🛵 Xe Máy',  badgeClass: 'badge badge-motorbike' },
  VAN:       { label: '🚐 Xe Van',  badgeClass: 'badge badge-van' },
  TRUCK:     { label: '🚚 Xe Tải',  badgeClass: 'badge badge-truck' },
};

const fmt = (min) =>
  `${String(Math.floor(min / 60)).padStart(2, '0')}:${String(min % 60).padStart(2, '0')}`;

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

const getVehicleTypeKey = (v) => {
  const raw = v.vehicle_type ?? v.vehicleType;
  const rawType = typeof raw === 'object' ? raw?.value : raw;
  return String(rawType || '').toUpperCase();
};

const EMPTY_FORM = {
  code: '', name: '', vehicle_type: 'TRUCK',
  capacity: '', gross_weight: '', max_volume: '',
  length: '', width: '', height: '',
  average_speed: '40', working_start: '08:00', working_end: '18:00',
  depot_id: '', is_active: '1',
};

const VehiclesPanel = ({ backend }) => {
  const [vehicles, setVehicles] = useState([]);
  const [depots,   setDepots]   = useState([]);
  const [loading,  setLoading]  = useState(true);
  const [error,    setError]    = useState(null);
  const [filter,   setFilter]   = useState('ALL');

  const [modalOpen,  setModalOpen]  = useState(false);
  const [editVehicle, setEditVehicle] = useState(null);
  const [form,       setForm]       = useState(EMPTY_FORM);
  const [submitting, setSubmitting] = useState(false);
  const [modalError, setModalError] = useState(null);
  const [deleteId,   setDeleteId]   = useState(null);
  const [deleting,   setDeleting]   = useState(false);

  const loadVehicles = useCallback(() => {
    setLoading(true);
    setError(null);
    vehiclesApi.getAll(backend)
      .then(res => setVehicles(extractList(res)))
      .catch(err => setError(err.message))
      .finally(() => setLoading(false));
  }, [backend]);

  useEffect(() => { loadVehicles(); }, [loadVehicles]);

  useEffect(() => {
    depotsApi.getAll(backend)
      .then(res => setDepots(extractList(res)))
      .catch(() => {});
  }, [backend]);

  const types    = ['ALL', 'MOTORBIKE', 'VAN', 'TRUCK'];
  const filtered = filter === 'ALL'
    ? vehicles
    : vehicles.filter(v => getVehicleTypeKey(v) === filter);
  const countByType = (t) => vehicles.filter(v => getVehicleTypeKey(v) === t).length;

  const openCreate = () => {
    setEditVehicle(null);
    setForm({ ...EMPTY_FORM, depot_id: depots[0]?.id ? String(depots[0].id) : '' });
    setModalError(null);
    setModalOpen(true);
  };

  const openEdit = (v) => {
    const typeKey = getVehicleTypeKey(v);
    const depotId = v.depot?.id ?? v.depot_id ?? v.depotId ?? '';
    setEditVehicle(v);
    setForm({
      code:          v.code || '',
      name:          v.name || '',
      vehicle_type:  typeKey || 'TRUCK',
      capacity:      String(v.capacity ?? ''),
      gross_weight:  String(v.gross_weight ?? v.grossWeight ?? ''),
      max_volume:    v.max_volume != null ? String(v.max_volume) : (v.maxVolume != null ? String(v.maxVolume) : ''),
      length:        v.length != null ? String(v.length) : '',
      width:         v.width  != null ? String(v.width)  : '',
      height:        v.height != null ? String(v.height) : '',
      average_speed: String(v.average_speed ?? v.averageSpeed ?? 40),
      working_start: minToTime(v.working_start ?? v.workingStart ?? 480),
      working_end:   minToTime(v.working_end   ?? v.workingEnd   ?? 1080),
      depot_id:      String(depotId),
      is_active:     String(v.is_active ?? v.isActive ?? 1),
    });
    setModalError(null);
    setModalOpen(true);
  };

  const handleChange = (field) => (e) =>
    setForm(f => ({ ...f, [field]: e.target.value }));

  const buildPayload = () => ({
    code:          form.code.trim().toUpperCase(),
    name:          form.name.trim(),
    vehicle_type:  form.vehicle_type,
    vehicleType:   form.vehicle_type,
    capacity:      parseInt(form.capacity, 10),
    gross_weight:  parseInt(form.gross_weight, 10),
    grossWeight:   parseInt(form.gross_weight, 10),
    max_volume:    form.max_volume !== '' ? parseFloat(form.max_volume) : null,
    maxVolume:     form.max_volume !== '' ? parseFloat(form.max_volume) : null,
    length:        form.length  !== '' ? parseFloat(form.length)  : null,
    width:         form.width   !== '' ? parseFloat(form.width)   : null,
    height:        form.height  !== '' ? parseFloat(form.height)  : null,
    average_speed: parseInt(form.average_speed, 10),
    averageSpeed:  parseInt(form.average_speed, 10),
    working_start: timeToMin(form.working_start),
    workingStart:  timeToMin(form.working_start),
    working_end:   timeToMin(form.working_end),
    workingEnd:    timeToMin(form.working_end),
    depot_id:      parseInt(form.depot_id, 10),
    depotId:       parseInt(form.depot_id, 10),
    is_active:     parseInt(form.is_active, 10),
    isActive:      parseInt(form.is_active, 10),
  });

  const handleSubmit = async () => {
    setModalError(null);
    if (!form.code || !form.name || !form.capacity || !form.gross_weight || !form.depot_id) {
      setModalError('Vui lòng điền đầy đủ các trường bắt buộc (*)');
      return;
    }
    if (timeToMin(form.working_end) <= timeToMin(form.working_start)) {
      setModalError('Giờ kết thúc phải sau giờ bắt đầu');
      return;
    }
    setSubmitting(true);
    try {
      const payload = buildPayload();
      if (editVehicle) {
        await vehiclesApi.update(editVehicle.id, payload, backend);
      } else {
        await vehiclesApi.create(payload, backend);
      }
      setModalOpen(false);
      loadVehicles();
    } catch (err) {
      setModalError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  const handleDelete = async (id) => {
    setDeleting(true);
    try {
      await vehiclesApi.delete(id, backend);
      setDeleteId(null);
      loadVehicles();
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
          {types.map(t => (
            <button
              key={t}
              className={`filter-pill ${filter === t ? 'active' : ''}`}
              onClick={() => setFilter(t)}
            >
              {t === 'ALL'
                ? `Tất cả (${vehicles.length})`
                : `${TYPE_META[t]?.label.split(' ')[0]} ${t === 'MOTORBIKE' ? 'Máy' : t === 'VAN' ? 'Van' : 'Tải'} (${countByType(t)})`}
            </button>
          ))}
        </div>
      </div>

      {/* List */}
      <div style={{ flex: 1, overflowY: 'auto', padding: '10px 12px' }}>
        <button className="btn-add" onClick={openCreate}>
          ＋ Thêm phương tiện
        </button>

        {loading && <div className="loading-text">⏳ Đang tải danh sách xe...</div>}
        {error   && <div className="error-box">⚠️ {error}</div>}
        {!loading && !error && filtered.length === 0 && (
          <div className="empty-state"><span className="icon">🚛</span>Không có xe nào</div>
        )}

        {filtered.map((v) => {
          const typeKey  = getVehicleTypeKey(v);
          const meta     = TYPE_META[typeKey] || TYPE_META.TRUCK;
          const isActive = v.is_active === 1 || v.isActive === 1 || v.is_active === true;

          return (
            <div key={v.id} className="card fade-in" style={{
              padding: '10px 12px',
              borderLeft: `4px solid ${isActive ? 'var(--color-success)' : 'var(--color-text-muted)'}`,
              opacity: isActive ? 1 : 0.6,
            }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px' }}>
                <span style={{ fontSize: '13px', fontWeight: '700', color: 'var(--color-text)' }}>{v.code}</span>
                <div style={{ display: 'flex', gap: '5px', alignItems: 'center' }}>
                  <span className={meta.badgeClass}>{meta.label}</span>
                  <span style={{
                    fontSize: '9px', fontWeight: '700', padding: '1px 5px', borderRadius: '3px',
                    backgroundColor: isActive ? 'rgba(16,185,129,0.15)' : 'rgba(100,116,139,0.15)',
                    color: isActive ? 'var(--color-success)' : 'var(--color-text-muted)',
                    border: `1px solid ${isActive ? 'rgba(16,185,129,0.3)' : 'rgba(100,116,139,0.3)'}`,
                  }}>
                    {isActive ? 'ACTIVE' : 'INACTIVE'}
                  </span>
                </div>
              </div>
              <div style={{ fontSize: '11px', color: 'var(--color-text-2)', marginBottom: '6px' }}>{v.name}</div>
              <div style={{ display: 'flex', gap: '6px', flexWrap: 'wrap' }}>
                <Tag label="⚖️" value={`${v.capacity} kg`} />
                {(v.max_volume ?? v.maxVolume) != null && <Tag label="📦" value={`${v.max_volume ?? v.maxVolume} m³`} />}
                <Tag label="🕐" value={`${fmt(v.working_start ?? v.workingStart ?? 480)} – ${fmt(v.working_end ?? v.workingEnd ?? 1080)}`} />
                {(v.average_speed ?? v.averageSpeed) != null && <Tag label="🏎️" value={`${v.average_speed ?? v.averageSpeed} km/h`} />}
              </div>
              <div className="crud-actions">
                <button className="btn-edit" onClick={() => openEdit(v)}>✏️ Sửa</button>
                <button className="btn-delete" onClick={() => setDeleteId(v.id)}>🗑 Xóa</button>
              </div>
            </div>
          );
        })}
      </div>

      {/* Create / Edit Modal */}
      {modalOpen && (
        <CrudModal
          title={editVehicle ? `✏️ Sửa xe: ${editVehicle.code}` : '➕ Thêm phương tiện mới'}
          onClose={() => setModalOpen(false)}
          onSubmit={handleSubmit}
          submitLabel={editVehicle ? 'Cập nhật' : 'Tạo xe'}
          loading={submitting}
          error={modalError}
        >
          <div className="form-grid">
            <div className="form-section-title">Thông tin cơ bản</div>

            <div className="form-group">
              <label className="form-label">Mã xe <span className="required">*</span></label>
              <input className="form-input" value={form.code} onChange={handleChange('code')}
                     placeholder="VD: XE-001" disabled={!!editVehicle} />
            </div>
            <div className="form-group">
              <label className="form-label">Loại xe <span className="required">*</span></label>
              <select className="form-select" value={form.vehicle_type} onChange={handleChange('vehicle_type')}>
                <option value="MOTORBIKE">🛵 Xe Máy</option>
                <option value="VAN">🚐 Xe Van</option>
                <option value="TRUCK">🚚 Xe Tải</option>
              </select>
            </div>
            <div className="form-group span-2">
              <label className="form-label">Tên xe <span className="required">*</span></label>
              <input className="form-input" value={form.name} onChange={handleChange('name')}
                     placeholder="VD: Honda Wave 110" />
            </div>

            <div className="form-section-title">Tải trọng & kích thước</div>

            <div className="form-group">
              <label className="form-label">Tải trọng (kg) <span className="required">*</span></label>
              <input className="form-input" type="number" min="1" value={form.capacity}
                     onChange={handleChange('capacity')} placeholder="500" />
            </div>
            <div className="form-group">
              <label className="form-label">Trọng tải tổng (kg) <span className="required">*</span></label>
              <input className="form-input" type="number" min="1" value={form.gross_weight}
                     onChange={handleChange('gross_weight')} placeholder="800" />
            </div>
            <div className="form-group">
              <label className="form-label">Thể tích max (m³)</label>
              <input className="form-input" type="number" step="0.01" value={form.max_volume}
                     onChange={handleChange('max_volume')} placeholder="1.5" />
            </div>
            <div className="form-group">
              <label className="form-label">Tốc độ TB (km/h)</label>
              <input className="form-input" type="number" min="1" max="200" value={form.average_speed}
                     onChange={handleChange('average_speed')} />
            </div>
            <div className="form-group">
              <label className="form-label">Dài (m)</label>
              <input className="form-input" type="number" step="0.01" value={form.length}
                     onChange={handleChange('length')} placeholder="3.5" />
            </div>
            <div className="form-group">
              <label className="form-label">Rộng (m)</label>
              <input className="form-input" type="number" step="0.01" value={form.width}
                     onChange={handleChange('width')} placeholder="1.8" />
            </div>

            <div className="form-section-title">Ca làm việc & Kho</div>

            <div className="form-group">
              <label className="form-label">Ca bắt đầu</label>
              <input className="form-input" type="time" value={form.working_start}
                     onChange={handleChange('working_start')} />
            </div>
            <div className="form-group">
              <label className="form-label">Ca kết thúc</label>
              <input className="form-input" type="time" value={form.working_end}
                     onChange={handleChange('working_end')} />
            </div>
            <div className="form-group">
              <label className="form-label">Kho (Depot) <span className="required">*</span></label>
              <select className="form-select" value={form.depot_id} onChange={handleChange('depot_id')}>
                <option value="">-- Chọn kho --</option>
                {depots.map(d => (
                  <option key={d.id} value={d.id}>{d.code} – {d.name}</option>
                ))}
              </select>
            </div>
            <div className="form-group">
              <label className="form-label">Trạng thái</label>
              <select className="form-select" value={form.is_active} onChange={handleChange('is_active')}>
                <option value="1">✅ Hoạt động</option>
                <option value="0">⛔ Ngừng</option>
              </select>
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
                Bạn có chắc muốn xóa phương tiện này? Hành động này <b style={{ color: 'var(--color-danger)' }}>không thể hoàn tác</b>.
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

export default VehiclesPanel;
