import { Button } from './Button.jsx'
import { Modal } from './Modal.jsx'

/** @param {{open: boolean, onClose: () => void, onConfirm: () => void, title: string, message: React.ReactNode, confirmLabel?: string, loading?: boolean}} props */
export function ConfirmDialog({
  open,
  onClose,
  onConfirm,
  title,
  message,
  confirmLabel = 'Confirmer',
  loading = false,
}) {
  return (
    <Modal
      open={open}
      onClose={onClose}
      title={title}
      footer={
        <>
          <Button variant="secondary" onClick={onClose}>
            Annuler
          </Button>
          <Button variant="danger" onClick={onConfirm} loading={loading}>
            {confirmLabel}
          </Button>
        </>
      }
    >
      <div className="text-base text-text">{message}</div>
    </Modal>
  )
}
