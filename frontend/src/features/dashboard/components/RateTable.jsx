import { Card } from '../../../components/ui/Card.jsx'
import { ResponsiveTable } from '../../../components/ui/ResponsiveTable.jsx'
import { formatFcfa } from '../../../lib/format.js'

/** @param {number} valeur */
function formatTaux(valeur) {
  return `${new Intl.NumberFormat('fr-FR', { maximumFractionDigits: 2 }).format(valeur)}\u202f%`
}

/**
 * Tableau des taux de recouvrement (classe ou niveau) tel que renvoyé par l'API.
 * @param {{title: string, rows: Array<object>, emptyLabel: string}} props
 */
export function RateTable({ title, rows, emptyLabel }) {
  const colonnes = [
    { key: 'name', header: 'Nom', render: (l) => <span className="font-semibold">{l.name}</span> },
    { key: 'expected', header: 'Attendu', className: 'text-right', render: (l) => <span className="tabular-nums">{formatFcfa(l.expected_amount)}</span> },
    { key: 'collected', header: 'Encaissé', className: 'text-right', render: (l) => <span className="tabular-nums">{formatFcfa(l.collected_amount)}</span> },
    { key: 'outstanding', header: 'Impayé', className: 'text-right', render: (l) => <span className="tabular-nums text-danger">{formatFcfa(l.outstanding_amount)}</span> },
    { key: 'rate', header: 'Taux', className: 'text-right', render: (l) => <span className="font-semibold tabular-nums">{formatTaux(l.recovery_rate)}</span> },
  ]

  return (
    <Card title={title}>
      {rows.length === 0 ? (
        <p className="text-sm text-text-muted">{emptyLabel}</p>
      ) : (
        <ResponsiveTable
          columns={colonnes}
          rows={rows}
          getKey={(l) => l.entity_id}
          renderCard={(l) => (
            <div>
              <div className="flex items-start justify-between gap-3">
                <p className="font-semibold text-text">{l.name}</p>
                <p className="font-bold tabular-nums text-primary">{formatTaux(l.recovery_rate)}</p>
              </div>
              <dl className="mt-2 grid grid-cols-2 gap-2 text-sm">
                <div><dt className="text-text-muted">Attendu</dt><dd className="tabular-nums">{formatFcfa(l.expected_amount)}</dd></div>
                <div><dt className="text-text-muted">Encaissé</dt><dd className="tabular-nums">{formatFcfa(l.collected_amount)}</dd></div>
                <div className="col-span-2"><dt className="text-text-muted">Impayé</dt><dd className="tabular-nums text-danger">{formatFcfa(l.outstanding_amount)}</dd></div>
              </dl>
            </div>
          )}
        />
      )}
    </Card>
  )
}
