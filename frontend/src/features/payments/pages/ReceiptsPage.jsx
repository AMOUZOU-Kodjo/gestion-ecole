import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { Card } from '../../../components/ui/Card.jsx'
import { Button } from '../../../components/ui/Button.jsx'
import { EmptyState } from '../../../components/ui/EmptyState.jsx'
import { ErrorState } from '../../../components/ui/ErrorState.jsx'
import { FormField } from '../../../components/ui/FormField.jsx'
import { Modal } from '../../../components/ui/Modal.jsx'
import { PageHeader } from '../../../components/ui/PageHeader.jsx'
import { Pagination } from '../../../components/ui/Pagination.jsx'
import { ResponsiveTable } from '../../../components/ui/ResponsiveTable.jsx'
import { Skeleton } from '../../../components/ui/Skeleton.jsx'
import { StatusBadge } from '../../../components/ui/StatusBadge.jsx'
import { Textarea } from '../../../components/ui/Textarea.jsx'
import { AlertIcon, DownloadIcon } from '../../../components/ui/icons.js'
import { messageErreur } from '../../../lib/api/erreur.js'
import { telechargerRecu } from '../../../lib/api/exports.js'
import { formatDateFr, formatFcfa } from '../../../lib/format.js'
import { peut } from '../../../lib/permissions.js'
import { useAuth } from '../../../app/auth-context.js'
import { useToast } from '../../../app/toast-context.js'
import { CancellationRequestsList } from '../components/CancellationRequestsList.jsx'
import { useDemandesAnnulation, useDemanderAnnulation, usePaiements, useRecus } from '../hooks.js'
import { schemaDemandeAnnulation } from '../schemas.js'

const TAILLE_PAGE = 20

export function ReceiptsPage() {
  const { utilisateur } = useAuth()
  const { notify } = useToast()
  const peutEncaisser = peut(utilisateur, 'collect')
  const peutGererAnnulations = utilisateur?.role === 'director'

  const [pageRecus, setPageRecus] = useState(1)
  const [pageDemandes, setPageDemandes] = useState(1)
  const [recuCible, setRecuCible] = useState(null)
  const [telechargementId, setTelechargementId] = useState(null)

  const recus = useRecus({ page: pageRecus, page_size: TAILLE_PAGE })
  const paiements = usePaiements({ page: 1, page_size: 200 })
  const demandes = useDemandesAnnulation({ page: pageDemandes, page_size: TAILLE_PAGE })
  const mutationDemande = useDemanderAnnulation()

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm({ resolver: zodResolver(schemaDemandeAnnulation), defaultValues: { reason: '' } })

  const paiementsParId = new Map((paiements.data?.items || []).map((p) => [p.id, p]))

  const ouvrirDemande = (recu) => {
    setRecuCible(recu)
    reset({ reason: '' })
  }

  const fermerDemande = () => {
    setRecuCible(null)
    reset({ reason: '' })
  }

  const telecharger = async (recu) => {
    setTelechargementId(recu.id)
    try {
      await telechargerRecu(recu.id, recu.number || 'recu')
    } catch (err) {
      notify('error', messageErreur(err, 'Impossible de télécharger le reçu.'))
    } finally {
      setTelechargementId(null)
    }
  }

  const soumettreDemande = handleSubmit(async (valeurs) => {
    if (!recuCible) return
    try {
      await mutationDemande.mutateAsync({ paymentId: recuCible.payment_id, reason: valeurs.reason.trim() })
      notify('success', "La demande d'annulation a été envoyée.")
      fermerDemande()
    } catch (err) {
      notify('error', messageErreur(err, "Impossible d'envoyer la demande d'annulation."))
    }
  })

  const colonnes = [
    { key: 'number', header: 'Numéro', render: (r) => <span className="font-semibold">{r.number}</span> },
    {
      key: 'issued_at',
      header: 'Date',
      render: (r) => formatDateFr(r.issued_at, { avecHeure: true }),
    },
    {
      key: 'amount',
      header: 'Montant',
      align: 'right',
      render: (r) => {
        const paiement = paiementsParId.get(r.payment_id)
        return <span className="tabular-nums">{paiement ? formatFcfa(paiement.amount) : '—'}</span>
      },
    },
    {
      key: 'status',
      header: 'Statut',
      render: (r) => <StatusBadge status={r.cancelled_at ? 'cancelled' : 'valid'} />,
    },
    {
      key: 'actions',
      header: 'Actions',
      align: 'right',
      render: (r) => (
        <div className="flex flex-wrap justify-end gap-2">
          <Button
            size="sm"
            variant="secondary"
            icon={DownloadIcon}
            onClick={() => telecharger(r)}
            loading={telechargementId === r.id}
          >
            PDF
          </Button>
          {peutEncaisser && !r.cancelled_at ? (
            <Button size="sm" variant="ghost" icon={AlertIcon} onClick={() => ouvrirDemande(r)}>
              Demander l'annulation
            </Button>
          ) : null}
        </div>
      ),
    },
  ]

  const items = recus.data?.items || []

  return (
    <div className="flex flex-col gap-6">
      <PageHeader
        title="Reçus"
        subtitle="Consultez les reçus émis, téléchargez le PDF et suivez les demandes d'annulation."
      />

      <Card title="Liste des reçus">
        {recus.isLoading ? <Skeleton lignes={5} /> : null}
        {recus.isError ? <ErrorState message={messageErreur(recus.error)} onRetry={() => recus.refetch()} /> : null}
        {!recus.isLoading && !recus.isError && items.length === 0 ? (
          <EmptyState title="Aucun reçu" description="Les reçus apparaîtront après les encaissements." />
        ) : null}
        {!recus.isLoading && !recus.isError && items.length > 0 ? (
          <>
            <ResponsiveTable
              columns={colonnes}
              rows={items}
              getKey={(r) => r.id}
              caption="Reçus"
              renderCard={(r) => {
                const paiement = paiementsParId.get(r.payment_id)
                return (
                  <div className="flex flex-col gap-2">
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <p className="text-base font-semibold text-text">{r.number}</p>
                        <p className="text-sm text-text-muted">{formatDateFr(r.issued_at, { avecHeure: true })}</p>
                      </div>
                      <StatusBadge status={r.cancelled_at ? 'cancelled' : 'valid'} />
                    </div>
                    <p className="text-sm text-text">
                      Montant : <span className="font-semibold tabular-nums">{paiement ? formatFcfa(paiement.amount) : '—'}</span>
                    </p>
                    <div className="flex flex-wrap gap-2 pt-1">
                      <Button size="sm" variant="secondary" icon={DownloadIcon} onClick={() => telecharger(r)} loading={telechargementId === r.id}>
                        PDF
                      </Button>
                      {peutEncaisser && !r.cancelled_at ? (
                        <Button size="sm" variant="ghost" icon={AlertIcon} onClick={() => ouvrirDemande(r)}>
                          Demander l'annulation
                        </Button>
                      ) : null}
                    </div>
                  </div>
                )
              }}
            />
            <Pagination
              page={pageRecus}
              pageSize={TAILLE_PAGE}
              total={recus.data?.total || 0}
              onChange={setPageRecus}
            />
          </>
        ) : null}
      </Card>

      <CancellationRequestsList
        demandes={demandes.data?.items || []}
        chargement={demandes.isLoading}
        erreur={demandes.isError ? demandes.error : null}
        onReessayer={() => demandes.refetch()}
        peutGerer={peutGererAnnulations}
      />
      {demandes.data ? (
        <Pagination
          page={pageDemandes}
          pageSize={TAILLE_PAGE}
          total={demandes.data.total || 0}
          onChange={setPageDemandes}
        />
      ) : null}

      <Modal
        open={Boolean(recuCible)}
        onClose={fermerDemande}
        title="Demander l'annulation d'un paiement"
        footer={
          <>
            <Button variant="secondary" onClick={fermerDemande}>
              Annuler
            </Button>
            <Button variant="danger" onClick={soumettreDemande} loading={mutationDemande.isPending}>
              Envoyer la demande
            </Button>
          </>
        }
      >
        <form className="flex flex-col gap-4" onSubmit={soumettreDemande} noValidate>
          <p className="text-sm text-text-muted">
            L'annulation sera effective seulement après validation par le directeur. Le reçu sera marqué annulé, jamais supprimé.
          </p>
          {recuCible ? (
            <p className="rounded-field bg-bg px-3 py-2 text-sm text-text">
              Reçu concerné : <span className="font-semibold">{recuCible.number}</span>
            </p>
          ) : null}
          <FormField label="Motif de l'annulation" htmlFor="cancel-reason" error={errors.reason?.message}>
            <Textarea
              id="cancel-reason"
              rows={4}
              maxLength={500}
              placeholder="Expliquez pourquoi ce paiement doit être annulé…"
              invalid={Boolean(errors.reason)}
              {...register('reason')}
            />
          </FormField>
        </form>
      </Modal>
    </div>
  )
}
