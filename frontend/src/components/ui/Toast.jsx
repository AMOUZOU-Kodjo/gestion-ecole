import { AlertIcon, CheckIcon, CloseIcon, InfoIcon } from './icons.js'
import { IconButton } from './IconButton.jsx'

/** @param {{id: string, type: 'success'|'error'|'info', message: string, onClose: (id: string) => void}} props */
export function Toast({ id, type, message, onClose }) {
  const configurations = {
    success: { icon: CheckIcon, classe: 'border-success text-success', titre: 'Succès' },
    error: { icon: AlertIcon, classe: 'border-danger text-danger', titre: 'Erreur' },
    info: { icon: InfoIcon, classe: 'border-info text-info', titre: 'Information' },
  }
  const { icon: Icone, classe, titre } = configurations[type] || configurations.info
  return (
    <div
      role={type === 'error' ? 'alert' : 'status'}
      className={`pointer-events-auto flex w-full items-start gap-3 rounded-box border-l-4 bg-surface p-3 shadow-lg ${classe}`}
    >
      <Icone size={20} strokeWidth={1.75} className="mt-0.5 shrink-0" aria-hidden="true" />
      <div className="min-w-0 flex-1">
        <p className="text-sm font-bold">{titre}</p>
        <p className="break-words text-sm text-text">{message}</p>
      </div>
      <IconButton label="Fermer la notification" icon={CloseIcon} onClick={() => onClose(id)} />
    </div>
  )
}
