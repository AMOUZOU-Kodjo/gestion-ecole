import { LoadingIcon } from './icons.js'

/** @param {{label?: string}} props */
export function Spinner({ label = 'Chargement…' }) {
  return (
    <div role="status" className="flex min-h-24 items-center justify-center gap-2 text-text-muted">
      <LoadingIcon size={24} strokeWidth={1.75} className="animate-spin" aria-hidden="true" />
      <span className="text-sm font-semibold">{label}</span>
    </div>
  )
}
