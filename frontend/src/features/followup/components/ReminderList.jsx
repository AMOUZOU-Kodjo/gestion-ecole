import { useState } from 'react'
import { Badge } from '../../../components/ui/Badge.jsx'
import { Button } from '../../../components/ui/Button.jsx'
import { Card } from '../../../components/ui/Card.jsx'
import { StatusBadge } from '../../../components/ui/StatusBadge.jsx'
import { Textarea } from '../../../components/ui/Textarea.jsx'
import { CheckIcon, CopyIcon, EditIcon, ExternalIcon, MessageIcon } from '../../../components/ui/icons.js'
import { formatDateFr, normalizeTogoPhone } from '../../../lib/format.js'

/**
 * Affiche une relance préparée et ses actions manuelles.
 * @param {{
 *   relance: object,
 *   peutGerer: boolean,
 *   onMarquerEnvoyee: (id: string) => void,
 *   onModifier: (id: string, corps: { body: string }) => Promise<void>,
 *   chargementId: string | null,
 *   onCopier: (texte: string) => void,
 * }} props
 */
function ReminderItem({ relance, peutGerer, onMarquerEnvoyee, onModifier, chargementId, onCopier }) {
  const [edition, setEdition] = useState(false)
  const [brouillon, setBrouillon] = useState(relance.body)
  const enCours = chargementId === relance.id
  const numero = relance.guardian_phone ? safeNormalise(relance.guardian_phone) : null

  return (
    <article className="rounded-box border border-border bg-surface p-4">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="font-semibold text-text">{relance.student_name}</p>
          <p className="text-xs text-text-muted">
            {relance.channel === 'whatsapp' ? 'WhatsApp' : 'SMS'}
            {numero ? ` · ${numero}` : relance.guardian_phone ? ` · ${relance.guardian_phone}` : ' · numéro indisponible'}
            {' · '}créée le {formatDateFr(relance.created_at, { avecHeure: true })}
          </p>
        </div>
        <div className="flex items-center gap-2">
          <StatusBadge status={relance.status} />
          {relance.sent_at ? <Badge tone="neutral">Envoyée le {formatDateFr(relance.sent_at, { avecHeure: true })}</Badge> : null}
        </div>
      </div>

      {edition ? (
        <div className="mt-3 space-y-2">
          <Textarea value={brouillon} onChange={(e) => setBrouillon(e.target.value)} rows={4} aria-label={`Modifier le message pour ${relance.student_name}`} />
          <div className="flex flex-wrap gap-2">
            <Button
              size="sm"
              loading={enCours}
              onClick={async () => {
                await onModifier(relance.id, { body: brouillon })
                setEdition(false)
              }}
            >
              Enregistrer
            </Button>
            <Button size="sm" variant="secondary" onClick={() => { setBrouillon(relance.body); setEdition(false) }}>
              Annuler
            </Button>
          </div>
        </div>
      ) : (
        <p className="mt-3 whitespace-pre-wrap text-sm text-text">{relance.body}</p>
      )}

      <div className="mt-3 flex flex-wrap gap-2">
        {relance.whatsapp_url ? (
          <a
            href={relance.whatsapp_url}
            target="_blank"
            rel="noopener noreferrer"
            className="btn btn-sm min-h-11 gap-2 border-border bg-surface font-semibold text-primary hover:bg-primary-soft"
          >
            <ExternalIcon size={16} strokeWidth={1.75} aria-hidden="true" />
            Ouvrir WhatsApp
          </a>
        ) : null}
        <Button variant="secondary" size="sm" icon={CopyIcon} onClick={() => onCopier(relance.body)}>
          Copier le message
        </Button>
        {peutGerer && relance.status === 'pending' && !edition ? (
          <Button variant="secondary" size="sm" icon={EditIcon} onClick={() => setEdition(true)}>
            Modifier
          </Button>
        ) : null}
        {peutGerer && relance.status === 'pending' ? (
          <Button size="sm" icon={CheckIcon} loading={enCours} onClick={() => onMarquerEnvoyee(relance.id)}>
            Marquer envoyée
          </Button>
        ) : null}
      </div>
    </article>
  )
}

function safeNormalise(valeur) {
  try {
    return normalizeTogoPhone(valeur)
  } catch {
    return null
  }
}

/**
 * Liste des relances préparées/envoyées.
 * @param {{
 *   relances: Array<object>,
 *   peutGerer: boolean,
 *   onMarquerEnvoyee: (id: string) => void,
 *   onModifier: (id: string, corps: { body: string }) => Promise<void>,
 *   chargementId: string | null,
 *   onCopier: (texte: string) => void,
 * }} props
 */
export function ReminderList({ relances, peutGerer, onMarquerEnvoyee, onModifier, chargementId, onCopier }) {
  return (
    <Card title="Relances préparées" actions={<span className="text-sm text-text-muted">{relances.length} élément(s)</span>}>
      {relances.length === 0 ? (
        <p className="text-sm text-text-muted">Aucune relance préparée pour le moment.</p>
      ) : (
        <div className="space-y-3">
          <p className="flex items-center gap-2 text-sm text-text-muted">
            <MessageIcon size={16} strokeWidth={1.75} aria-hidden="true" />
            Préparez, copiez le lien/message, puis confirmez manuellement l’envoi.
          </p>
          {relances.map((relance) => (
            <ReminderItem
              key={relance.id}
              relance={relance}
              peutGerer={peutGerer}
              onMarquerEnvoyee={onMarquerEnvoyee}
              onModifier={onModifier}
              chargementId={chargementId}
              onCopier={onCopier}
            />
          ))}
        </div>
      )}
    </Card>
  )
}
