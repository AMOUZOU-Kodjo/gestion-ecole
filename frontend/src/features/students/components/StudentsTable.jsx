import { Link } from 'react-router-dom'
import { ResponsiveTable } from '../../../components/ui/ResponsiveTable.jsx'
import { StatusBadge } from '../../../components/ui/StatusBadge.jsx'

/**
 * @param {{ rows: import('../../../lib/api/types.js').Student[] }} props
 */
export function StudentsTable({ rows }) {
  const colonnes = [
    { key: 'matricule', header: 'Matricule', render: (eleve) => <span className="font-mono text-xs">{eleve.matricule}</span> },
    {
      key: 'nom',
      header: 'Nom',
      render: (eleve) => (
        <span className="font-semibold text-text">
          {eleve.last_name} {eleve.first_name}
        </span>
      ),
    },
    { key: 'level', header: 'Niveau', render: (eleve) => eleve.level_name || '—' },
    { key: 'classroom', header: 'Classe', render: (eleve) => eleve.classroom_name || '—' },
    { key: 'sex', header: 'Sexe', render: (eleve) => eleve.sex || '—' },
    { key: 'status', header: 'Statut', render: (eleve) => <StatusBadge status={eleve.status} /> },
    {
      key: 'actions',
      header: 'Action',
      align: 'right',
      render: (eleve) => (
        <Link to={`/eleves/${eleve.id}`} className="btn btn-sm min-h-10 border-border bg-surface text-primary hover:bg-primary-soft">
          Voir
        </Link>
      ),
    },
  ]

  return (
    <ResponsiveTable
      columns={colonnes}
      rows={rows}
      getKey={(eleve) => eleve.id}
      caption="Liste des élèves"
      renderCard={(eleve) => (
        <div className="flex flex-col gap-3">
          <div className="flex items-start justify-between gap-3">
            <div>
              <p className="text-base font-bold text-text">
                {eleve.last_name} {eleve.first_name}
              </p>
              <p className="font-mono text-xs text-text-muted">{eleve.matricule}</p>
            </div>
            <StatusBadge status={eleve.status} />
          </div>
          <p className="text-sm text-text-muted">{eleve.level_name || '—'} · {eleve.classroom_name || '—'}</p>
          <p className="text-sm text-text-muted">Sexe : {eleve.sex || '—'}</p>
          <Link to={`/eleves/${eleve.id}`} className="btn btn-sm min-h-11 border-border bg-surface text-primary hover:bg-primary-soft">
            Voir la fiche
          </Link>
        </div>
      )}
    />
  )
}
