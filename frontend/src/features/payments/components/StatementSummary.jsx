import { Card } from '../../../components/ui/Card.jsx'
import { EmptyState } from '../../../components/ui/EmptyState.jsx'
import { ErrorState } from '../../../components/ui/ErrorState.jsx'
import { Skeleton } from '../../../components/ui/Skeleton.jsx'
import { StatusBadge } from '../../../components/ui/StatusBadge.jsx'
import { formatDateFr, formatFcfa } from '../../../lib/format.js'
import { messageErreur } from '../../../lib/api/erreur.js'
import { MoneyIcon } from '../../../components/ui/icons.js'

/**
 * Affiche la situation d'un élève (soldes renvoyés par l'API).
 * @param {{situation: object | undefined, chargement: boolean, erreur: unknown, onReessayer: () => void}} props
 */
export function StatementSummary({ situation, chargement, erreur, onReessayer }) {
  if (chargement) return <Skeleton lignes={6} />
  if (erreur) return <ErrorState message={messageErreur(erreur)} onRetry={onReessayer} />
  if (!situation) {
    return (
      <EmptyState
        title="Aucun élève sélectionné"
        description="Recherchez puis sélectionnez un élève pour afficher sa situation."
        icon={MoneyIcon}
      />
    )
  }

  const frais = situation.fees || []

  return (
    <div className="flex flex-col gap-4">
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <MontantCarte label="Total dû" valeur={situation.total_due} />
        <MontantCarte label="Total payé" valeur={situation.total_paid} />
        <MontantCarte label="Solde restant" valeur={situation.balance} accent />
        <MontantCarte label="Montant en retard" valeur={situation.overdue_amount} />
      </div>

      <Card title="Échéances">
        {frais.length === 0 ? (
          <EmptyState title="Aucune échéance" description="Aucune échéance n'est disponible pour cet élève." />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[560px] border-collapse text-sm">
              <thead>
                <tr className="border-b border-border text-left text-xs font-bold uppercase tracking-wide text-text-muted">
                  <th className="px-3 py-2">Libellé</th>
                  <th className="px-3 py-2">Échéance</th>
                  <th className="px-3 py-2 text-right">Dû</th>
                  <th className="px-3 py-2 text-right">Payé</th>
                  <th className="px-3 py-2 text-right">Solde</th>
                  <th className="px-3 py-2">Statut</th>
                </tr>
              </thead>
              <tbody>
                {frais.map((ligne) => (
                  <tr key={ligne.id} className="border-b border-border last:border-0">
                    <td className="px-3 py-3">{ligne.label}</td>
                    <td className="px-3 py-3">{formatDateFr(ligne.due_date)}</td>
                    <td className="px-3 py-3 text-right tabular-nums">{formatFcfa(ligne.amount_due)}</td>
                    <td className="px-3 py-3 text-right tabular-nums">{formatFcfa(ligne.amount_paid)}</td>
                    <td className="px-3 py-3 text-right font-semibold tabular-nums">{formatFcfa(ligne.balance)}</td>
                    <td className="px-3 py-3">
                      <StatusBadge status={ligne.status} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  )
}

/**
 * @param {{label: string, valeur: number, accent?: boolean}} props
 */
function MontantCarte({ label, valeur, accent = false }) {
  return (
    <div className={`rounded-box border p-4 ${accent ? 'border-primary bg-primary-soft' : 'border-border bg-surface'}`}>
      <p className="text-sm font-semibold text-text-muted">{label}</p>
      <p className={`mt-1 text-xl font-bold tabular-nums ${accent ? 'text-primary' : 'text-text'}`}>
        {formatFcfa(valeur)}
      </p>
    </div>
  )
}
