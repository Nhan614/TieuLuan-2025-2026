import React, { useEffect, useState, useCallback } from 'react';
import { depotsApi } from '../api/apiClient';
import CrudModal from '../components/CrudModal';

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

const EMPTY_FORM = {
  code: '', name: '', address: '',
  latitude: '', longitude: '',
  working_start: '08:00', working_end: '18:00',
  is_active: '1',
};

const DepotsPanel = ({ backend }) => {
  const [depots,   setDepots]   = useState([]);
  const [loading,  setLoading]  = useState(true);
  const [error,    setError]    = useState(null);

  const [modalOpen,  setModalOpen]  = useState(false);
  const [editDepot,  setEditDepot]  = useState(null);
  const [form,       setForm]       = useState(EMPTY_FORM);
  const [submitting, setSubmitting] = useState(false);
  const [modalError, setModalError] = useState(null);
  const [deleteId,   setDeleteId]   = useState(null);
  const [deleting,   setDeleting]   = useState(false);

  const loadDepots = useCallback(() => {
    setLoading(true);
    setError(null);
    depotsApi.getAll(backend)
      .then(res => setDepots(extractList(res)))
      .catch(err => setError(err.message))
      .finally(() => setLoading(false));
  }, [backend]);

  useEffect(() => { loadDepots(); }, [loadDepots]);

  const openCreate = () => {
    setEditDepot(null);
    setForm(EMPTY_FORM);
    setModalError(null);
    setModalOpen(true);
  };

  const openEdit = (depot) => {
    setEditDepot(depot);
    setForm({
      code:          depot.code || '',
      name:          depot.name || '',
      address:       depot.address || '',
      latitude:      String(depot.latitude ?? ''),
      longitude:     String(depot.longitude ?? ''),
      working_start: minToTime(depot.working_start ?? depot.workingStart ?? 480),
      working_end:   minToTime(depot.working_end   ?? depot.workingEnd   ?? 1080),
      is_active:     String(depot.is_active ?? depot.isActive ?? 1),
    });
    setModalError(null);
    setModalOpen(true);
  };

  const handleChange = (field) => (e) =>
    setForm(f => ({ ...f, [field]: e.target.value }));

  const buildPayload = () => ({
    code:          form.code.trim().toUpperCase(),
    name:          form.name.trim(),
    address:       form.address.trim(),
    latitude:      parseFloat(form.latitude),
    longitude:     parseFloat(form.longitude),
    working_start: timeToMin(form.working_start),
    workingStart:  timeToMin(form.working_start),
    working_end:   timeToMin(form.working_end),
    workingEnd:    timeToMin(form.working_end),
    is_active:     parseInt(form.is_active, 10),
    isActive:      parseInt(form.is_active, 10),
  });

  const handleSubmit = async () => {
    setModalError(null);
    if (!form.code || !form.name || !form.address || !form.latitude || !form.longitude) {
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
      if (editDepot) {
        await depotsApi.update(editDepot.id, payload, backend);
      } else {
        await depotsApi.create(payload, backend);
      }
      setModalOpen(false);
      loadDepots();
    } catch (err) {
      setModalError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  const handleDelete = async (id) => {
    setDeleting(true);
    try {
      await depotsApi.delete(id, backend);
      setDeleteId(null);
      loadDepots();
    } catch (err) {
      setError(err.message);
    } finally {
      setDeleting(false);
    }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%', overflow: 'hidden' }}>
      <div style={{ flex: 1, overflowY: 'auto', padding: '10px 12px' }}>
        <button className="btn-add" onClick={openCreate}>
          ＋ Thêm kho
        </button>

        {loading && <div className="loading-text">⏳ Đang tải thông tin kho...</div>}
        {error   && <div className="error-box">⚠️ {error}</div>}
        {!loading && !error && depots.length === 0 && (
          <div className="empty-state"><span className="icon">🏢</span>Không có depot nào</div>
        )}

        {depots.map((depot) => {
          const isActive = depot.is_active === 1 || depot.isActive === 1 || depot.is_active === true;
          return (
            <div key={depot.id} className="card fade-in" style={{
              padding: '12px',
              borderLeft: `4px solid ${isActive ? 'var(--color-danger)' : 'var(--color-text-muted)'}`,
            }}>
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
              <div style={{ fontSize: '12px', fontWeight: '600', color: 'var(--color-text)', marginBottom: '4px' }}>
                {depot.name}
              </div>
              <div style={{ fontSize: '11px', color: 'var(--color-text-muted)', marginBottom: '8px', lineHeight: '1.4' }}>
                📍 {depot.address}
              </div>
              <div style={{ display: 'flex', gap: '6px', marginBottom: '6px' }}>
                <Tag label="📍 Lat" value={depot.latitude?.toFixed(5)} />
                <Tag label="Lon" value={depot.longitude?.toFixed(5)} />
              </div>
              <div style={{ display: 'flex', gap: '6px' }}>
                <Tag label="🕐" value={`${fmt(depot.working_start ?? depot.workingStart ?? 480)} – ${fmt(depot.working_end ?? depot.workingEnd ?? 1080)}`} />
              </div>
              <div className="crud-actions">
                <button className="btn-edit" onClick={() => openEdit(depot)}>✏️ Sửa</button>
                <button className="btn-delete" onClick={() => setDeleteId(depot.id)}>🗑 Xóa</button>
              </div>
            </div>
          );
        })}
      </div>

      {/* Create / Edit Modal */}
      {modalOpen && (
        <CrudModal
          title={editDepot ? `✏️ Sửa kho: ${editDepot.code}` : '➕ Thêm kho mới'}
          onClose={() => setModalOpen(false)}
          onSubmit={handleSubmit}
          submitLabel={editDepot ? 'Cập nhật' : 'Tạo kho'}
          loading={submitting}
          error={modalError}
        >
          <div className="form-grid">
            <div className="form-section-title">Thông tin kho</div>

            <div className="form-group">
              <label className="form-label">Mã kho <span className="required">*</span></label>
              <input className="form-input" value={form.code} onChange={handleChange('code')}
                     placeholder="VD: DEPOT-HCM1" disabled={!!editDepot} />
            </div>
            <div className="form-group">
              <label className="form-label">Trạng thái</label>
              <select className="form-select" value={form.is_active} onChange={handleChange('is_active')}>
                <option value="1">✅ Hoạt động</option>
                <option value="0">⛔ Ngừng</option>
              </select>
            </div>
            <div className="form-group span-2">
              <label className="form-label">Tên kho <span className="required">*</span></label>
              <input className="form-input" value={form.name} onChange={handleChange('name')}
                     placeholder="Kho Quận 1" />
            </div>
            <div className="form-group span-2">
              <label className="form-label">Địa chỉ <span className="required">*</span></label>
              <input className="form-input" value={form.address} onChange={handleChange('address')}
                     placeholder="123 Đinh Tiên Hoàng, Quận 1, TP.HCM" />
            </div>

            <div className="form-section-title">Tọa độ</div>

            <div className="form-group">
              <label className="form-label">Latitude <span className="required">*</span></label>
              <input className="form-input" type="number" step="0.000001" value={form.latitude}
                     onChange={handleChange('latitude')} placeholder="10.7769" />
            </div>
            <div className="form-group">
              <label className="form-label">Longitude <span className="required">*</span></label>
              <input className="form-input" type="number" step="0.000001" value={form.longitude}
                     onChange={handleChange('longitude')} placeholder="106.7009" />
            </div>

            <div className="form-section-title">Ca làm việc</div>

            <div className="form-group">
              <label className="form-label">Mở cửa</label>
              <input className="form-input" type="time" value={form.working_start}
                     onChange={handleChange('working_start')} />
            </div>
            <div className="form-group">
              <label className="form-label">Đóng cửa</label>
              <input className="form-input" type="time" value={form.working_end}
                     onChange={handleChange('working_end')} />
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
                Bạn có chắc muốn xóa kho này? Các xe thuộc kho sẽ mất liên kết.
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
