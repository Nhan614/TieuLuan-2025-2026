import React, { useEffect, useState, useCallback } from 'react';
import { ordersApi } from '../api/apiClient';
import CrudModal from '../components/CrudModal';
import MapPickerModal from '../components/MapPickerModal';

const STATUS_LABEL = {
  PENDING:    '⏳ Chờ',
  ASSIGNED:   '✅ Đã gán',
  DELIVERING: '🚚 Đang giao',
  COMPLETED:  '✔ Hoàn thành',
  CANCELLED:  '✖ Huỷ',
};

// Convert "HH:MM" → minutes
const timeToMin = (t) => {
  if (!t) return 0;
  const [h, m] = t.split(':').map(Number);
  return h * 60 + (m || 0);
};
// Convert minutes → "HH:MM"
const minToTime = (min) => {
  if (min == null) return '';
  return `${String(Math.floor(min / 60)).padStart(2, '0')}:${String(min % 60).padStart(2, '0')}`;
};

const EMPTY_FORM = {
  code: '', customer_name: '', customer_phone: '', address: '',
  latitude: '', longitude: '', demand: '', volume: '',
  service_time: '5', time_window_start: '08:00', time_window_end: '18:00',
  priority: '1', status: 'PENDING', note: '',
};

// Extract data from ApiResponse wrapper (both backends return {status, message, data})
const extractList = (res) => Array.isArray(res) ? res : (res?.data ?? []);

const OrdersPanel = ({ backend }) => {
  const [orders, setOrders]   = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError]     = useState(null);
  const [filter, setFilter]   = useState('ALL');

  // Modal state
  const [modalOpen,  setModalOpen]  = useState(false);
  const [editOrder,  setEditOrder]  = useState(null); // null = create
  const [form,       setForm]       = useState(EMPTY_FORM);
  const [submitting, setSubmitting] = useState(false);
  const [modalError, setModalError] = useState(null);

  // Map picker
  const [mapPickerOpen, setMapPickerOpen] = useState(false);

  // Delete confirm
  const [deleteId, setDeleteId] = useState(null);
  const [deleting, setDeleting] = useState(false);

  const loadOrders = useCallback(() => {
    setLoading(true);
    setError(null);
    ordersApi.getAll(backend)
      .then(res => setOrders(extractList(res)))
      .catch(err => setError(err.message))
      .finally(() => setLoading(false));
  }, [backend]);

  useEffect(() => { loadOrders(); }, [loadOrders]);

  const statuses = ['ALL', 'PENDING', 'ASSIGNED', 'DELIVERING', 'COMPLETED', 'CANCELLED'];
  const filtered = filter === 'ALL' ? orders : orders.filter(o => o.status === filter);
  const countByStatus = (s) => orders.filter(o => o.status === s).length;

  // Open create modal
  const openCreate = () => {
    setEditOrder(null);
    setForm(EMPTY_FORM);
    setModalError(null);
    setModalOpen(true);
  };

  // Open edit modal
  const openEdit = (order) => {
    setEditOrder(order);
    setForm({
      code:               order.code || '',
      customer_name:      order.customer_name || order.customerName || '',
      customer_phone:     order.customer_phone || order.customerPhone || '',
      address:            order.address || '',
      latitude:           String(order.latitude ?? ''),
      longitude:          String(order.longitude ?? ''),
      demand:             String(order.demand ?? ''),
      volume:             order.volume != null ? String(order.volume) : '',
      service_time:       String(order.service_time ?? order.serviceTime ?? 5),
      time_window_start:  minToTime(order.time_window_start ?? order.timeWindowStart),
      time_window_end:    minToTime(order.time_window_end   ?? order.timeWindowEnd),
      priority:           String(order.priority ?? 1),
      status:             order.status || 'PENDING',
      note:               order.note || '',
    });
    setModalError(null);
    setModalOpen(true);
  };

  const handleChange = (field) => (e) =>
    setForm(f => ({ ...f, [field]: e.target.value }));

  // Build payload for both backends (FastAPI uses snake_case, Quarkus uses camelCase)
  const buildPayload = () => ({
    code:               form.code.trim().toUpperCase(),
    customer_name:      form.customer_name.trim(),
    customerName:       form.customer_name.trim(),
    customer_phone:     form.customer_phone.trim() || null,
    customerPhone:      form.customer_phone.trim() || null,
    address:            form.address.trim(),
    latitude:           parseFloat(form.latitude),
    longitude:          parseFloat(form.longitude),
    demand:             parseInt(form.demand, 10),
    volume:             form.volume !== '' ? parseFloat(form.volume) : null,
    service_time:       parseInt(form.service_time, 10),
    serviceTime:        parseInt(form.service_time, 10),
    time_window_start:  timeToMin(form.time_window_start),
    timeWindowStart:    timeToMin(form.time_window_start),
    time_window_end:    timeToMin(form.time_window_end),
    timeWindowEnd:      timeToMin(form.time_window_end),
    priority:           parseInt(form.priority, 10),
    status:             form.status,
    note:               form.note.trim() || null,
  });

  const handleSubmit = async () => {
    setModalError(null);
    // Client-side basic check
    if (!form.code || !form.customer_name || !form.address || !form.latitude || !form.longitude || !form.demand) {
      setModalError('Vui lòng điền đầy đủ các trường bắt buộc (*)');
      return;
    }
    if (timeToMin(form.time_window_end) <= timeToMin(form.time_window_start)) {
      setModalError('Giờ kết thúc phải sau giờ bắt đầu');
      return;
    }
    setSubmitting(true);
    try {
      const payload = buildPayload();
      if (editOrder) {
        await ordersApi.update(editOrder.id, payload, backend);
      } else {
        await ordersApi.create(payload, backend);
      }
      setModalOpen(false);
      loadOrders();
    } catch (err) {
      setModalError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  const handleDelete = async (id) => {
    setDeleting(true);
    try {
      await ordersApi.delete(id, backend);
      setDeleteId(null);
      loadOrders();
    } catch (err) {
      setError(err.message);
    } finally {
      setDeleting(false);
    }
  };

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%', overflow: 'hidden' }}>
      {/* Filter bar */}
      <div style={{ padding: '10px 12px', borderBottom: '1px solid var(--color-border-dim)', flexShrink: 0 }}>
        <div style={{ display: 'flex', gap: '4px', flexWrap: 'wrap' }}>
          {statuses.map(s => (
            <button
              key={s}
              className={`filter-pill ${filter === s ? 'active' : ''}`}
              onClick={() => setFilter(s)}
            >
              {s === 'ALL' ? `Tất cả (${orders.length})` : `${STATUS_LABEL[s]} (${countByStatus(s)})`}
            </button>
          ))}
        </div>
      </div>

      {/* List */}
      <div style={{ flex: 1, overflowY: 'auto', padding: '10px 12px' }}>
        <button className="btn-add" onClick={openCreate}>
          ＋ Thêm đơn hàng
        </button>

        {loading && <div className="loading-text">⏳ Đang tải danh sách đơn hàng...</div>}
        {error   && <div className="error-box">⚠️ {error}</div>}
        {!loading && !error && filtered.length === 0 && (
          <div className="empty-state"><span className="icon">📦</span>Không có đơn hàng nào</div>
        )}

        {filtered.map((order) => {
          const twStart = minToTime(order.time_window_start ?? order.timeWindowStart);
          const twEnd   = minToTime(order.time_window_end   ?? order.timeWindowEnd);
          return (
            <div key={order.id} className="card fade-in" style={{ padding: '10px 12px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '5px' }}>
                <span style={{ fontSize: '12px', fontWeight: '700', color: 'var(--color-text)' }}>
                  📦 {order.code}
                </span>
                <span className={`badge badge-${order.status}`}>
                  {STATUS_LABEL[order.status] || order.status}
                </span>
              </div>
              <div style={{ fontSize: '11px', color: 'var(--color-text-2)', marginBottom: '3px' }}>
                👤 {order.customer_name}
                {order.customer_phone && <span style={{ color: 'var(--color-text-muted)' }}> · {order.customer_phone}</span>}
              </div>
              <div style={{ fontSize: '11px', color: 'var(--color-text-muted)', marginBottom: '5px', lineHeight: '1.4' }}>
                📍 {order.address}
              </div>
              <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
                <Tag label="⚖️" value={`${order.demand} kg`} />
                {order.volume  != null && <Tag label="📦" value={`${order.volume} m³`} />}
                <Tag label="🕐" value={`${twStart} – ${twEnd}`} />
                {order.priority > 1 && <Tag label="⭐" value={`P${order.priority}`} color="var(--color-warning)" />}
              </div>
              {/* Actions */}
              <div className="crud-actions">
                <button className="btn-edit" onClick={() => openEdit(order)}>✏️ Sửa</button>
                <button className="btn-delete" onClick={() => setDeleteId(order.id)}>🗑 Xóa</button>
              </div>
            </div>
          );
        })}
      </div>

      {/* Create / Edit Modal */}
      {modalOpen && (
        <CrudModal
          title={editOrder ? `✏️ Sửa đơn: ${editOrder.code}` : '➕ Thêm đơn hàng mới'}
          onClose={() => setModalOpen(false)}
          onSubmit={handleSubmit}
          submitLabel={editOrder ? 'Cập nhật' : 'Tạo đơn'}
          loading={submitting}
          error={modalError}
        >
          <div className="form-grid">
            <div className="form-section-title">Thông tin cơ bản</div>

            <div className="form-group">
              <label className="form-label">Mã đơn <span className="required">*</span></label>
              <input className="form-input" value={form.code} onChange={handleChange('code')}
                     placeholder="VD: ORD-001" disabled={!!editOrder} />
            </div>
            <div className="form-group">
              <label className="form-label">Trạng thái</label>
              <select className="form-select" value={form.status} onChange={handleChange('status')}>
                {Object.entries(STATUS_LABEL).map(([k, v]) => (
                  <option key={k} value={k}>{v}</option>
                ))}
              </select>
            </div>

            <div className="form-group span-2">
              <label className="form-label">Tên khách hàng <span className="required">*</span></label>
              <input className="form-input" value={form.customer_name} onChange={handleChange('customer_name')}
                     placeholder="Nguyễn Văn A" />
            </div>
            <div className="form-group span-2">
              <label className="form-label">Số điện thoại</label>
              <input className="form-input" value={form.customer_phone} onChange={handleChange('customer_phone')}
                     placeholder="0901234567" />
            </div>
            <div className="form-group span-2">
              <label className="form-label">Địa chỉ <span className="required">*</span></label>
              <input className="form-input" value={form.address} onChange={handleChange('address')}
                     placeholder="123 Lê Lợi, Quận 1, TP.HCM" />
            </div>

            <div className="form-section-title">Tọa độ</div>

            {/* Map picker button – full width */}
            <div className="form-group span-2" style={{ marginBottom: '4px' }}>
              <button
                type="button"
                onClick={() => setMapPickerOpen(true)}
                style={{
                  width: '100%', padding: '7px 12px',
                  background: 'var(--color-surface)',
                  border: '1px dashed var(--color-border)',
                  borderRadius: '6px', cursor: 'pointer',
                  fontSize: '12px', color: 'var(--color-accent)',
                  fontWeight: '600', transition: 'background 0.2s',
                }}
                onMouseEnter={e => e.currentTarget.style.background = 'var(--color-surface-2)'}
                onMouseLeave={e => e.currentTarget.style.background = 'var(--color-surface)'}
              >
                📍 Chọn vị trí trên bản đồ
              </button>
            </div>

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

            <div className="form-section-title">Yêu cầu giao hàng</div>

            <div className="form-group">
              <label className="form-label">Trọng lượng (kg) <span className="required">*</span></label>
              <input className="form-input" type="number" min="1" value={form.demand}
                     onChange={handleChange('demand')} placeholder="50" />
            </div>
            <div className="form-group">
              <label className="form-label">Thể tích (m³)</label>
              <input className="form-input" type="number" step="0.01" min="0" value={form.volume}
                     onChange={handleChange('volume')} placeholder="0.5" />
            </div>
            <div className="form-group">
              <label className="form-label">Thời gian phục vụ (phút)</label>
              <input className="form-input" type="number" min="1" max="480" value={form.service_time}
                     onChange={handleChange('service_time')} />
            </div>
            <div className="form-group">
              <label className="form-label">Độ ưu tiên (1–10)</label>
              <input className="form-input" type="number" min="1" max="10" value={form.priority}
                     onChange={handleChange('priority')} />
            </div>

            <div className="form-section-title">Khung thời gian giao</div>

            <div className="form-group">
              <label className="form-label">Từ giờ <span className="required">*</span></label>
              <input className="form-input" type="time" value={form.time_window_start}
                     onChange={handleChange('time_window_start')} />
            </div>
            <div className="form-group">
              <label className="form-label">Đến giờ <span className="required">*</span></label>
              <input className="form-input" type="time" value={form.time_window_end}
                     onChange={handleChange('time_window_end')} />
            </div>

            <div className="form-group span-2">
              <label className="form-label">Ghi chú</label>
              <textarea className="form-textarea" value={form.note} onChange={handleChange('note')}
                        placeholder="Ghi chú thêm..." rows={2} />
            </div>
          </div>
        </CrudModal>
      )}

      {/* Map Picker Modal */}
      {mapPickerOpen && (
        <MapPickerModal
          initialLat={form.latitude}
          initialLng={form.longitude}
          orders={orders}
          onConfirm={(lat, lng) => {
            setForm(f => ({ ...f, latitude: lat, longitude: lng }));
          }}
          onClose={() => setMapPickerOpen(false)}
        />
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
                Bạn có chắc muốn xóa đơn hàng này? Hành động này <b style={{ color: 'var(--color-danger)' }}>không thể hoàn tác</b>.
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

const Tag = ({ label, value, color }) => (
  <span style={{
    display: 'inline-flex', alignItems: 'center', gap: '3px',
    fontSize: '10px', color: color || 'var(--color-text-2)',
    backgroundColor: 'var(--color-surface)',
    border: '1px solid var(--color-border-dim)',
    padding: '2px 6px', borderRadius: '4px',
  }}>
    {label} {value}
  </span>
);

export default OrdersPanel;
