import { Badge } from './Badge.jsx'
import { AlertIcon, CheckIcon, InfoIcon, LoadingIcon } from './icons.js'

const STATUTS = {
  paid: { label: 'Payé', tone: 'success', icon: CheckIcon },
  valid: { label: 'Valide', tone: 'success', icon: CheckIcon },
  fulfilled: { label: 'Honorée', tone: 'success', icon: CheckIcon },
  approved: { label: 'Approuvé', tone: 'success', icon: CheckIcon },
  active: { label: 'Actif', tone: 'success', icon: CheckIcon },
  partial: { label: 'Partiel', tone: 'warning', icon: InfoIcon },
  open: { label: 'Ouverte', tone: 'warning', icon: InfoIcon },
  enrolled: { label: 'Inscrit', tone: 'primary', icon: CheckIcon },
  pending: { label: 'En attente', tone: 'warning', icon: LoadingIcon },
  sent: { label: 'Envoyée', tone: 'info', icon: CheckIcon },
  unpaid: { label: 'Impayé', tone: 'danger', icon: AlertIcon },
  overdue: { label: 'En retard', tone: 'danger', icon: AlertIcon },
  cancelled: { label: 'Annulé', tone: 'danger', icon: AlertIcon },
  rejected: { label: 'Rejeté', tone: 'danger', icon: AlertIcon },
  transferred: { label: 'Transféré', tone: 'info', icon: InfoIcon },
  dropped: { label: 'Abandonné', tone: 'neutral', icon: InfoIcon },
  archived: { label: 'Archivé', tone: 'neutral', icon: InfoIcon },
}

/**
 * Un statut est toujours annoncé par une couleur, un texte et une icône.
 * @param {{status: string, label?: string}} props
 */
export function StatusBadge({ status, label }) {
  const configuration = STATUTS[status] || { label: status || '—', tone: 'neutral', icon: InfoIcon }
  const Icone = configuration.icon
  return (
    <Badge tone={configuration.tone}>
      <Icone size={14} strokeWidth={1.75} aria-hidden="true" />
      {label || configuration.label}
    </Badge>
  )
}
