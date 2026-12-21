import { Button } from '../../../components/ui/Button.jsx'
import { Card } from '../../../components/ui/Card.jsx'
import { StatusBadge } from '../../../components/ui/StatusBadge.jsx'
import { CheckIcon, CloseIcon } from '../../../components/ui/icons.js'
import { formatDateFr, formatFcfa } from '../../../lib/format.js'

/**
 * Liste des promesses de paiement avec clôture manuelle.
 * @param {{
 *   promesses: Array<object>,
 *   peutGerer: boolean,
 *   onClore: (id: string, status: 'fulfilled'|'cancelled') => void,
 *   chargementId: string | null,
 * }} props
 */
export function PromiseList({ promesses, peutGerer, onClore, chargementId }) {
  return (
    <Card title="Promesses de paiement" actions={<span className="text-sm text-text-muted">{promesses.length} élément(s)</span>}>
      {promesses.length === 0 ? (
        <p className="text-sm text-text-muted">Aucune promesse enregistrée.</p>
      ) : (
        <div className="space-y-3">
          {promesses.map((promesse) => {
            const enCours = chargementId === promesse.id
            return (
              <article key={promesse.id} className="rounded-box border border-border bg-surface p-4">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <p className="font-semibold text-text">{promesse.student_name}</p>
                    <p className="text-sm text-text-muted">
                      Date promise : {formatDateFr(promesse.promised_date)} · Montant : <span className="font-semibold tabular-nums text-text">{formatFcfa(promesse.amount)}</span>
                    </p>
                    {promesse.note ? <p className="mt-1 text-sm text-text-muted">{promesse.note}</p> : null}
                  </div>
                  <StatusBadge status={promesse.status} />
                </div>
                {peutGerer && promesse.status === 'pending' ? (
                  <div className="mt-3 flex flex-wrap gap-2">
                    <Button size="sm" icon={CheckIcon} loading={enCours} onClick={() => onClore(promesse.id, 'fulfilled')}>
                      Marquer honorée
                    </Button>
                    <Button size="sm" variant="secondary" icon={CloseIcon} disabled={enCours} onClick={() => onClore(promesse.id, 'cancelled')}>
                      Annuler la promesse
                    </Button>
                  </div>
                ) : null}
              </article>
            )
          })}
        </div>
      )}
    </Card>
  )
}
