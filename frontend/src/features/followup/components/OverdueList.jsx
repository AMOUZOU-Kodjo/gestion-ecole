import { Badge } from '../../../components/ui/Badge.jsx'
import { ResponsiveTable } from '../../../components/ui/ResponsiveTable.jsx'
import { formatDateFr, formatFcfa } from '../../../lib/format.js'

/**
 * Liste des échéances en retard avec sélection par élève.
 * @param {{
 *   lignes: Array<object>,
 *   selection: Set<string>,
 *   onToggle: (studentId: string) => void,
 *   onToggleTout: () => void,
 *   toutSelectionne: boolean,
 * }} props
 */
export function OverdueList({ lignes, selection, onToggle, onToggleTout, toutSelectionne }) {
  const colonnes = [
    {
      key: 'sel',
      header: (
        <input
          type="checkbox"
          className="checkbox checkbox-sm"
          checked={toutSelectionne}
          onChange={onToggleTout}
          aria-label="Sélectionner tous les élèves visibles"
        />
      ),
      render: (ligne) => (
        <input
          type="checkbox"
          className="checkbox checkbox-sm"
          checked={selection.has(ligne.student_id)}
          onChange={() => onToggle(ligne.student_id)}
          aria-label={`Sélectionner ${ligne.student_name}`}
        />
      ),
    },
    { key: 'matricule', header: 'Matricule', render: (l) => <span className="font-mono text-xs">{l.matricule}</span> },
    { key: 'eleve', header: 'Élève', render: (l) => <span className="font-semibold">{l.student_name}</span> },
    { key: 'classe', header: 'Classe', render: (l) => l.classroom_name },
    { key: 'niveau', header: 'Niveau', render: (l) => l.level_name },
    { key: 'frais', header: 'Échéance', render: (l) => l.fee_label },
    { key: 'date', header: 'Échéance du', render: (l) => formatDateFr(l.due_date) },
    {
      key: 'retard',
      header: 'Retard',
      render: (l) => <Badge tone="danger">{l.days_late} j</Badge>,
    },
    {
      key: 'solde',
      header: 'Solde',
      className: 'text-right',
      render: (l) => <span className="font-semibold tabular-nums text-danger">{formatFcfa(l.balance)}</span>,
    },
  ]

  return (
    <ResponsiveTable
      columns={colonnes}
      rows={lignes}
      getKey={(l) => l.fee_id}
      caption="Échéances en retard"
      renderCard={(l) => (
        <div className="flex gap-3">
          <input
            type="checkbox"
            className="checkbox checkbox-sm mt-1"
            checked={selection.has(l.student_id)}
            onChange={() => onToggle(l.student_id)}
            aria-label={`Sélectionner ${l.student_name}`}
          />
          <div className="min-w-0 flex-1">
            <div className="flex items-start justify-between gap-2">
              <div>
                <p className="font-semibold text-text">{l.student_name}</p>
                <p className="text-xs text-text-muted font-mono">{l.matricule} · {l.classroom_name}</p>
              </div>
              <Badge tone="danger">{l.days_late} j</Badge>
            </div>
            <p className="mt-2 text-sm text-text-muted">{l.fee_label} · échéance du {formatDateFr(l.due_date)}</p>
            <p className="mt-1 text-base font-bold tabular-nums text-danger">{formatFcfa(l.balance)}</p>
          </div>
        </div>
      )}
    />
  )
}
