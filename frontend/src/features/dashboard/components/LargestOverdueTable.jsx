import { Card } from '../../../components/ui/Card.jsx'
import { ResponsiveTable } from '../../../components/ui/ResponsiveTable.jsx'
import { formatFcfa } from '../../../lib/format.js'

/**
 * Tableau des plus gros impayés tel que renvoyé par l'API.
 * @param {{rows: Array<{student_id: string, matricule: string, student_name: string, amount: number}>}} props
 */
export function LargestOverdueTable({ rows }) {
  const colonnes = [
    { key: 'matricule', header: 'Matricule', render: (l) => <span className="font-mono text-xs">{l.matricule}</span> },
    { key: 'name', header: 'Élève', render: (l) => <span className="font-semibold">{l.student_name}</span> },
    { key: 'amount', header: 'Montant impayé', className: 'text-right', render: (l) => <span className="font-semibold tabular-nums text-danger">{formatFcfa(l.amount)}</span> },
  ]

  return (
    <Card title="Plus gros impayés">
      {rows.length === 0 ? (
        <p className="text-sm text-text-muted">Aucun impayé sur la période.</p>
      ) : (
        <ResponsiveTable
          columns={colonnes}
          rows={rows}
          getKey={(l) => l.student_id}
          renderCard={(l) => (
            <div className="flex items-start justify-between gap-3">
              <div>
                <p className="font-semibold text-text">{l.student_name}</p>
                <p className="font-mono text-xs text-text-muted">{l.matricule}</p>
              </div>
              <p className="font-bold tabular-nums text-danger">{formatFcfa(l.amount)}</p>
            </div>
          )}
        />
      )}
    </Card>
  )
}
