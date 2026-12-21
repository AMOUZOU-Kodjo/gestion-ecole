import { useState } from 'react'
import { SearchInput } from '../../../components/ui/SearchInput.jsx'
import { EmptyState } from '../../../components/ui/EmptyState.jsx'
import { Skeleton } from '../../../components/ui/Skeleton.jsx'
import { StatusBadge } from '../../../components/ui/StatusBadge.jsx'
import { StudentsIcon } from '../../../components/ui/icons.js'
import { messageErreur } from '../../../lib/api/erreur.js'
import { useDebounce } from '../../../hooks/useDebounce.js'
import { useRechercheEleves } from '../hooks.js'

/**
 * Recherche débouncée d'élève et sélection.
 * @param {{onSelect: (eleve: object) => void, selectedId?: string | null}} props
 */
export function StudentSearchPicker({ onSelect, selectedId }) {
  const [recherche, setRecherche] = useState('')
  const differee = useDebounce(recherche, 350)
  const { data, isLoading, isError, error } = useRechercheEleves(differee)
  const resultats = data?.items || []

  return (
    <div className="flex flex-col gap-3">
      <SearchInput
        value={recherche}
        onChange={setRecherche}
        label="Rechercher un élève"
        placeholder="Nom, matricule ou téléphone du parent…"
      />

      {recherche.trim().length > 0 && recherche.trim().length < 2 ? (
        <p className="text-sm text-text-muted">Saisissez au moins 2 caractères.</p>
      ) : null}

      {isLoading ? <Skeleton lignes={3} /> : null}

      {isError ? (
        <p role="alert" className="text-sm font-medium text-danger">
          {messageErreur(error, 'Impossible de rechercher les élèves.')}
        </p>
      ) : null}

      {!isLoading && !isError && differee.trim().length >= 2 && resultats.length === 0 ? (
        <EmptyState
          title="Aucun élève trouvé"
          description="Vérifiez le nom, le matricule ou le numéro de téléphone."
          icon={StudentsIcon}
        />
      ) : null}

      {resultats.length > 0 ? (
        <ul className="flex flex-col divide-y divide-border rounded-box border border-border bg-surface">
          {resultats.map((eleve) => {
            const selectionne = eleve.id === selectedId
            return (
              <li key={eleve.id}>
                <button
                  type="button"
                  onClick={() => onSelect(eleve)}
                  className={`flex w-full items-center justify-between gap-3 px-4 py-3 text-left transition-colors hover:bg-primary-soft ${selectionne ? 'bg-primary-soft' : ''}`}
                  aria-pressed={selectionne}
                >
                  <div className="min-w-0">
                    <p className="truncate text-sm font-semibold text-text">
                      {eleve.last_name} {eleve.first_name}
                    </p>
                    <p className="text-xs text-text-muted">Matricule : {eleve.matricule}</p>
                  </div>
                  <StatusBadge status={eleve.status} />
                </button>
              </li>
            )
          })}
        </ul>
      ) : null}
    </div>
  )
}
