import React, { useEffect, useRef } from 'react';

/**
 * CrudModal – Generic modal dùng cho Create / Edit.
 *
 * Props:
 *   title       {string}   – Modal title
 *   onClose     {fn}       – Callback khi đóng
 *   onSubmit    {fn}       – Async callback khi submit (async)
 *   submitLabel {string}   – Label nút submit
 *   loading     {bool}     – Trạng thái loading
 *   error       {string}   – Error message từ backend
 *   children    {ReactNode} – Form content
 */
const CrudModal = ({
  title,
  onClose,
  onSubmit,
  submitLabel = 'Lưu',
  loading = false,
  error = null,
  children,
}) => {
  const overlayRef = useRef();

  // Close on Escape
  useEffect(() => {
    const handler = (e) => { if (e.key === 'Escape') onClose(); };
    window.addEventListener('keydown', handler);
    return () => window.removeEventListener('keydown', handler);
  }, [onClose]);

  const handleOverlayClick = (e) => {
    if (e.target === overlayRef.current) onClose();
  };

  return (
    <div className="modal-overlay" ref={overlayRef} onClick={handleOverlayClick}>
      <div className="modal-box">
        {/* Header */}
        <div className="modal-header">
          <span className="modal-title">{title}</span>
          <button className="modal-close" onClick={onClose} aria-label="Đóng">✕</button>
        </div>

        {/* Body */}
        <div className="modal-body">
          {error && (
            <div className="modal-error">
              ⚠️ {error}
            </div>
          )}
          {children}
        </div>

        {/* Footer */}
        <div className="modal-footer">
          <button className="btn-cancel" onClick={onClose} disabled={loading}>
            Huỷ
          </button>
          <button
            className="btn-submit"
            onClick={onSubmit}
            disabled={loading}
          >
            {loading && <span className="submit-spinner" />}
            {loading ? 'Đang lưu...' : submitLabel}
          </button>
        </div>
      </div>
    </div>
  );
};

export default CrudModal;
