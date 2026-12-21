import { Card } from './Card.jsx'

/** @param {{label: string, value: React.ReactNode, hint?: string, icon?: React.ComponentType<{size?:number,strokeWidth?:number}>}} props */
export function StatCard({ label, value, hint, icon: Icone }) {
  return (
    <Card>
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="text-sm font-semibold text-text-muted">{label}</p>
          <p className="mt-1 text-2xl font-bold tabular-nums text-text">{value}</p>
          {hint ? <p className="mt-1 text-xs text-text-muted">{hint}</p> : null}
        </div>
        {Icone ? (
          <span className="rounded-field bg-primary-soft p-2 text-primary">
            <Icone size={20} strokeWidth={1.75} aria-hidden="true" />
          </span>
        ) : null}
      </div>
    </Card>
  )
}
