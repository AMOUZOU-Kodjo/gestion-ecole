import { useState } from 'react'
import { Button } from '../../../components/ui/Button.jsx'
import { Card } from '../../../components/ui/Card.jsx'
import { EmptyState } from '../../../components/ui/EmptyState.jsx'
import { ErrorState } from '../../../components/ui/ErrorState.jsx'
import { FormField } from '../../../components/ui/FormField.jsx'
import { Modal } from '../../../components/ui/Modal.jsx'
import { ResponsiveTable } from '../../../components/ui/ResponsiveTable.jsx'
import { Skeleton } from '../../../components/ui/Skeleton.jsx'
import { StatusBadge } from '../../../components/ui/StatusBadge.jsx'
import { Textarea } from '../../../components/ui/Textarea.jsx'
import { CheckIcon, CloseIcon } from '../../../components/ui/icons.js'
import { messageErreur } from '../../../lib/api/erreur.js'
import { formatDateFr } from '../../../lib/format.js'
import { useToast } from '../../../app/toast-context.js'
import { useApprouverAnnulation, useRejeterAnnulation } from '../hooks.js'

/**
 * @param {{demandes: object[], chargement: boolean, erreur: unknown, onReessayer: () => void, peutGerer: boolean}} props
 */
export function CancellationRequestsList({ demandes, chargement, erreur, onReessayer, peutGerer }) {
  const { notify } = useToast()
  const approuver = useApprouverAnnulation()
  const rejeter = useRejeterAnnulation()
  const [action, setAction] = useState(null) // { type: 'approve'|'reject', demande }
  const [motif, setMotif] = useState('')

  const fermer = () => {
    setAction(null)
    setMotif('')
  }

  const confirmer = async () => {
    if (!action) return
    try {
      const variables = { id: action.demande.id, reason: motif.trim() || undefined }
      if (action.type === 'approve') {
        await approuver.mutateAsync(variables)
        notify('success', "Demande d'annulation approuvée.")
      } else {
        await rejeter.mutateAsync(variables)
        notify('success', "Demande d'annulation rejetée.")
      }
      fermer()
    } catch (err) {
      notify('error', messageErreur(err, "Impossible de traiter la demande."))
    }
  }

  const colonnes = [
    { key: 'payment_id', header: 'Paiement', render: (l) => <span className="font-mono text-xs">{l.payment_id?.slice(0, 8)}…</span> },
    { key: 'reason', header: 'Motif', render: (l) => <span className="max-w-xs truncate">{l.reason}</span> },
    { key: 'status', header: 'Statut', render: (l) => <StatusBadge status={l.status} /> },
    { key: 'created', header: 'Demandée le', render: (l) => formatDateFr(l.created_at) },
    {
      key: 'actions',
      header: 'Actions',
      align: 'right',
      render: (l) =>
        peutGerer && l.status === 'pending' ? (
          <div className="flex justify-end gap-2">
            <Button size="sm" variant="secondary" icon={CheckIcon} onClick={() => setAction({ type: 'approve', demande: l })}>
              Approuver
            </Button>
            <Button size="sm" variant="danger" icon={CloseIcon} onClick={() => setAction({ type: 'reject', demande: l })}>
              Rejeter
            </Button>
          </div>
        ) : (
          <span className="text-sm text-text-muted">—</span>
        ),
    },
  ]

  return (
    <Card title="Demandes d'annulation">
      {chargement ? <Skeleton lignes={4} /> : null}
      {erreur ? <ErrorState message={messageErreur(erreur)} onRetry={onReessayer} /> : null}
      {!chargement && !erreur && demandes.length === 0 ? (
        <EmptyState title="Aucune demande d'annulation" description="Les demandes apparaîtront ici." />
      ) : null}
      {!chargement && !erreur && demandes.length > 0 ? (
        <ResponsiveTable
          columns={colonnes}
          rows={demandes}
          getKey={(l) => l.id}
          caption="Demandes d'annulation"
          renderCard={(l) => (
            <div className="flex flex-col gap-2">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <p className="text-sm font-semibold text-text">Paiement {l.payment_id?.slice(0, 8)}…</p>
                  <p className="text-sm text-text-muted">{formatDateFr(l.created_at)}</p>
                </div>
                <StatusBadge status={l.status} />
              </div>
              <p className="text-sm text-text">{l.reason}</p>
              {peutGerer && l.status === 'pending' ? (
                <div className="flex flex-wrap gap-2 pt-1">
                  <Button size="sm" variant="secondary" icon={CheckIcon} onClick={() => setAction({ type: 'approve', demande: l })}>
                    Approuver
                  </Button>
                  <Button size="sm" variant="danger" icon={CloseIcon} onClick={() => setAction({ type: 'reject', demande: l })}>
                    Rejeter
                  </Button>
                </div>
              ) : null}
            </div>
          )}
        />
      ) : null}

      <Modal
        open={Boolean(action)}
        onClose={fermer}
        title={action?.type === 'approve' ? "Approuver l'annulation" : "Rejeter l'annulation"}
        footer={
          <>
            <Button variant="secondary" onClick={fermer}>
              Annuler
            </Button>
            <Button
              variant={action?.type === 'approve' ? 'primary' : 'danger'}
              onClick={confirmer}
              loading={approuver.isPending || rejeter.isPending}
            >
              {action?.type === 'approve' ? 'Approuver' : 'Rejeter'}
            </Button>
          </>
        }
      >
        <div className="flex flex-col gap-4">
          <p className="text-sm text-text-muted">
            {action?.type === 'approve'
              ? "L'approbation annulera le paiement et recalculera les soldes des échéances."
              : 'La demande sera rejetée et le paiement restera valide.'}
          </p>
          {action?.demande?.reason ? (
            <p className="rounded-field bg-bg px-3 py-2 text-sm text-text">
              <span className="font-semibold">Motif du caissier :</span> {action.demande.reason}
            </p>
          ) : null}
          <FormField label="Commentaire (optionnel)" htmlFor="decision-reason">
            <Textarea
              id="decision-reason"
              value={motif}
              onChange={(e) => setMotif(e.target.value)}
              placeholder="Ajouter un commentaire…"
              rows={3}
              maxLength={500}
            />
          </FormField>
        </div>
      </Modal>
    </Card>
  )
}
