import { AlertIcon, RefreshIcon } from './icons.js'
import { Button } from './Button.jsx'

/** @param {{title?: string, message?: string, onRetry?: () => void}} props */
export function ErrorState({
  title = 'Impossible de charger les données',
  message = 'Vérifiez votre connexion puis réessayez.',
  onRetry,
}) {
  return (
    <div role="alert" className="flex flex-col items-center gap-2 rounded-box border border-danger bg-surface px-4 py-10 text-center">
      <AlertIcon size={32} strokeWidth={1.75} className="text-danger" aria-hidden="true" />
      <h3 className="text-base font-bold text-text">{title}</h3>
      <p className="max-w-md text-sm text-text-muted">{message}</p>
      {onRetry ? (
        <Button variant="secondary" icon={RefreshIcon} onClick={onRetry}>
          Réessayer
        </Button>
      ) : null}
    </div>
  )
}
