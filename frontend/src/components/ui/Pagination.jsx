import { NextIcon, PreviousIcon } from './icons.js'

/** @param {{page: number, pageSize: number, total: number, onChange: (page: number) => void}} props */
export function Pagination({ page, pageSize, total, onChange }) {
  const pages = Math.max(1, Math.ceil(total / pageSize))
  if (total === 0) return null
  return (
    <nav aria-label="Pagination" className="flex flex-wrap items-center justify-between gap-3 pt-4">
      <p className="text-sm text-text-muted">
        Page <span className="font-bold tabular-nums text-text">{page}</span> sur{' '}
        <span className="font-bold tabular-nums text-text">{pages}</span> · {total} résultat{total > 1 ? 's' : ''}
      </p>
      <div className="flex gap-2">
        <button
          type="button"
          className="btn btn-sm min-h-11 border-border bg-surface text-text disabled:opacity-40"
          disabled={page <= 1}
          onClick={() => onChange(page - 1)}
        >
          <PreviousIcon size={18} strokeWidth={1.75} />
          Précédent
        </button>
        <button
          type="button"
          className="btn btn-sm min-h-11 border-border bg-surface text-text disabled:opacity-40"
          disabled={page >= pages}
          onClick={() => onChange(page + 1)}
        >
          Suivant
          <NextIcon size={18} strokeWidth={1.75} />
        </button>
      </div>
    </nav>
  )
}
