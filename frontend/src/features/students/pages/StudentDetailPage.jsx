import { useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { useAuth } from '../../../app/auth-context.js'
import { useToast } from '../../../app/toast-context.js'
import { Button } from '../../../components/ui/Button.jsx'
import { Card } from '../../../components/ui/Card.jsx'
import { EmptyState } from '../../../components/ui/EmptyState.jsx'
import { ErrorState } from '../../../components/ui/ErrorState.jsx'
import { PageHeader } from '../../../components/ui/PageHeader.jsx'
import { Skeleton } from '../../../components/ui/Skeleton.jsx'
import { StatusBadge } from '../../../components/ui/StatusBadge.jsx'
import { DownloadIcon, EditIcon, StudentsIcon } from '../../../components/ui/icons.js'
import { useDisclosure } from '../../../hooks/useDisclosure.js'
import { messageErreur } from '../../../lib/api/erreur.js'
import { telechargerSituation } from '../../../lib/api/exports.js'
import { formatDateFr, formatFcfa } from '../../../lib/format.js'
import { peut } from '../../../lib/permissions.js'
import { AccountCredentialsModal } from '../components/AccountCredentialsModal.jsx'
import { LinkGuardianModal } from '../components/LinkGuardianModal.jsx'
import { StudentEditModal } from '../components/StudentEditModal.jsx'
import { useEleve, useInscriptions, useModifierEleve, useSituationEleve, useTuteurs } from '../hooks.js'

/**
 * @param {{ label: string, value: React.ReactNode }} props
 */
function ChampLecture({ label, value }) {
  return (
    <div>
      <p className="text-xs font-bold uppercase tracking-wide text-text-muted">{label}</p>
      <p className="mt-1 text-sm text-text">{value || '—'}</p>
    </div>
  )
}

/** @returns {JSX.Element} */
export function StudentDetailPage() {
  const { id } = useParams()
  const navigate = useNavigate()
  const { utilisateur } = useAuth()
  const { notify } = useToast()
  const edition = useDisclosure(false)
  const liaisonParent = useDisclosure(false)
  const [comptesGeneres, setComptesGeneres] = useState([])
  const [telechargement, setTelechargement] = useState('')

  const eleve = useEleve(id)
  const inscriptions = useInscriptions(id)
  const tuteurs = useTuteurs(id)
  const situation = useSituationEleve(id)
  const modifier = useModifierEleve()

  const peutGerer = peut(utilisateur, 'manageStudents')
  const donneesEleve = eleve.data

  const lancerTelechargement = async (format) => {
    if (!donneesEleve) return
    setTelechargement(format)
    try {
      await telechargerSituation(donneesEleve.id, format, donneesEleve.matricule)
    } catch (erreur) {
      notify('error', messageErreur(erreur))
    } finally {
      setTelechargement('')
    }
  }

  const enregistrerModification = async (donnees) => {
    try {
      await modifier.mutateAsync({ id, corps: donnees })
      notify('success', 'Élève modifié avec succès.')
      edition.fermer()
    } catch (erreur) {
      notify('error', messageErreur(erreur))
    }
  }

  if (eleve.isLoading) return <Skeleton lignes={8} />
  if (eleve.isError) {
    return <ErrorState message={messageErreur(eleve.error)} onRetry={() => eleve.refetch()} />
  }
  if (!donneesEleve) {
    return <EmptyState icon={StudentsIcon} title="Élève introuvable" description="Cette fiche n'existe pas ou n'est pas accessible." />
  }

  const lignesInscriptions = inscriptions.data?.items || []
  const lignesTuteurs = tuteurs.data?.items || []
  const etat = situation.data

  return (
    <div className="flex flex-col gap-5">
      <PageHeader
        title={`${donneesEleve.last_name} ${donneesEleve.first_name}`}
        subtitle={`Matricule ${donneesEleve.matricule}`}
        backTo="← Retour aux élèves"
        onBack={() => navigate('/eleves')}
        actions={
          peutGerer ? (
            <Button variant="secondary" icon={EditIcon} onClick={edition.ouvrir}>
              Modifier
            </Button>
          ) : null
        }
      />

      <Card>
        <div className="mb-4 flex flex-wrap items-center gap-3">
          <h2 className="text-lg font-bold text-text">Informations</h2>
          <StatusBadge status={donneesEleve.status} />
          {donneesEleve.archived_at ? <StatusBadge status="archived" /> : null}
        </div>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <ChampLecture label="Nom" value={donneesEleve.last_name} />
          <ChampLecture label="Prénom" value={donneesEleve.first_name} />
          <ChampLecture label="Date de naissance" value={formatDateFr(donneesEleve.birth_date)} />
          <ChampLecture label="Sexe" value={donneesEleve.sex === 'F' ? 'Féminin' : donneesEleve.sex === 'M' ? 'Masculin' : donneesEleve.sex} />
        </div>
      </Card>

      <div className="grid gap-5 lg:grid-cols-2">
        <Card title="Inscriptions">
          {inscriptions.isLoading ? <Skeleton lignes={3} /> : null}
          {inscriptions.isError ? <ErrorState message={messageErreur(inscriptions.error)} onRetry={() => inscriptions.refetch()} /> : null}
          {!inscriptions.isLoading && !inscriptions.isError && lignesInscriptions.length === 0 ? (
            <EmptyState title="Aucune inscription" description="Cet élève n'a pas encore d'inscription." />
          ) : null}
          {lignesInscriptions.length > 0 ? (
            <div className="flex flex-col gap-3">
              {lignesInscriptions.map((inscription) => (
                <div key={inscription.id} className="flex flex-wrap items-center justify-between gap-2 rounded-box border border-border px-3 py-3">
                  <div>
                    <p className="text-sm font-semibold text-text">Classe : {inscription.classroom_id}</p>
                    <p className="text-xs text-text-muted">Année : {inscription.academic_year_id}</p>
                  </div>
                  <StatusBadge status={inscription.status} />
                </div>
              ))}
            </div>
          ) : null}
        </Card>

        <Card
          title="Parents / tuteurs"
          actions={
            peutGerer ? (
              <Button variant="secondary" size="sm" onClick={liaisonParent.ouvrir}>
                Lier un parent
              </Button>
            ) : null
          }
        >
          {tuteurs.isLoading ? <Skeleton lignes={3} /> : null}
          {tuteurs.isError ? <ErrorState message={messageErreur(tuteurs.error)} onRetry={() => tuteurs.refetch()} /> : null}
          {!tuteurs.isLoading && !tuteurs.isError && lignesTuteurs.length === 0 ? (
            <EmptyState title="Aucun tuteur" description="Aucun parent ou tuteur n'est lié à cet élève." />
          ) : null}
          {lignesTuteurs.length > 0 ? (
            <div className="flex flex-col gap-3">
              {lignesTuteurs.map((lien) => (
                <div key={lien.id} className="rounded-box border border-border px-3 py-3">
                  <p className="text-sm font-semibold text-text">{lien.guardian?.full_name || lien.full_name || 'Tuteur'}</p>
                  <p className="text-sm text-text-muted">{lien.guardian?.phone || lien.phone || '—'}</p>
                  <p className="text-xs text-text-muted">
                    {lien.relationship || 'Lien non précisé'} {lien.is_primary ? '· Principal' : ''}
                  </p>
                </div>
              ))}
            </div>
          ) : null}
        </Card>
      </div>

      <LinkGuardianModal
        open={liaisonParent.estOuvert}
        onClose={liaisonParent.fermer}
        studentId={id}
        onAccount={(compte) => setComptesGeneres([compte])}
      />

      <AccountCredentialsModal
        open={comptesGeneres.length > 0}
        onClose={() => setComptesGeneres([])}
        accounts={comptesGeneres}
      />

      <Card>
        <div className="mb-4 flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
          <div>
            <h2 className="text-lg font-bold text-text">Situation financière</h2>
            <p className="mt-1 text-sm text-text-muted">Montants affichés tels que renvoyés par l'API.</p>
          </div>
          <div className="flex flex-wrap gap-2">
            {['csv', 'xlsx', 'pdf'].map((format) => (
              <Button
                key={format}
                variant="secondary"
                size="sm"
                icon={DownloadIcon}
                loading={telechargement === format}
                onClick={() => lancerTelechargement(format)}
              >
                Export {format.toUpperCase()}
              </Button>
            ))}
          </div>
        </div>

        {situation.isLoading ? <Skeleton lignes={5} /> : null}
        {situation.isError ? <ErrorState message={messageErreur(situation.error)} onRetry={() => situation.refetch()} /> : null}

        {etat ? (
          <div className="flex flex-col gap-4">
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
              <div className="rounded-box border border-border bg-bg p-3">
                <p className="text-xs font-bold uppercase tracking-wide text-text-muted">Total dû</p>
                <p className="mt-1 text-lg font-bold tabular-nums text-text">{formatFcfa(etat.total_due)}</p>
              </div>
              <div className="rounded-box border border-border bg-bg p-3">
                <p className="text-xs font-bold uppercase tracking-wide text-text-muted">Total payé</p>
                <p className="mt-1 text-lg font-bold tabular-nums text-success">{formatFcfa(etat.total_paid)}</p>
              </div>
              <div className="rounded-box border border-border bg-bg p-3">
                <p className="text-xs font-bold uppercase tracking-wide text-text-muted">Solde</p>
                <p className="mt-1 text-lg font-bold tabular-nums text-text">{formatFcfa(etat.balance)}</p>
              </div>
              <div className="rounded-box border border-border bg-bg p-3">
                <p className="text-xs font-bold uppercase tracking-wide text-text-muted">Impayé échu</p>
                <p className="mt-1 text-lg font-bold tabular-nums text-danger">{formatFcfa(etat.overdue_amount)}</p>
              </div>
            </div>

            <div className="grid gap-4 lg:grid-cols-2">
              <div>
                <h3 className="mb-2 text-sm font-bold text-text">Échéances</h3>
                {(etat.fees || []).length === 0 ? (
                  <p className="text-sm text-text-muted">Aucune échéance.</p>
                ) : (
                  <div className="flex flex-col gap-2">
                    {etat.fees.map((frais) => (
                      <div key={frais.id} className="flex flex-wrap items-center justify-between gap-2 rounded-box border border-border px-3 py-2">
                        <div>
                          <p className="text-sm font-medium text-text">{frais.label}</p>
                          <p className="text-xs text-text-muted">Échéance : {formatDateFr(frais.due_date)}</p>
                        </div>
                        <div className="text-right">
                          <p className="text-sm font-semibold tabular-nums text-text">{formatFcfa(frais.amount_due - frais.discount_amount - frais.amount_paid)}</p>
                          <StatusBadge status={frais.status} />
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              <div>
                <h3 className="mb-2 text-sm font-bold text-text">Paiements</h3>
                {(etat.payments || []).length === 0 ? (
                  <p className="text-sm text-text-muted">Aucun paiement.</p>
                ) : (
                  <div className="flex flex-col gap-2">
                    {etat.payments.map((paiement) => (
                      <div key={paiement.id} className="flex flex-wrap items-center justify-between gap-2 rounded-box border border-border px-3 py-2">
                        <div>
                          <p className="text-sm font-medium text-text">{formatDateFr(paiement.paid_at, { avecHeure: true })}</p>
                          <p className="text-xs text-text-muted">{paiement.receipt_number || 'Reçu en attente'}</p>
                        </div>
                        <div className="text-right">
                          <p className="text-sm font-semibold tabular-nums text-text">{formatFcfa(paiement.amount)}</p>
                          <StatusBadge status={paiement.status} />
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>

            {(etat.promises || []).length > 0 ? (
              <div>
                <h3 className="mb-2 text-sm font-bold text-text">Promesses de paiement</h3>
                <div className="flex flex-col gap-2">
                  {etat.promises.map((promesse) => (
                    <div key={promesse.id} className="flex flex-wrap items-center justify-between gap-2 rounded-box border border-border px-3 py-2">
                      <div>
                        <p className="text-sm font-medium text-text">{formatDateFr(promesse.promised_date)}</p>
                        {promesse.note ? <p className="text-xs text-text-muted">{promesse.note}</p> : null}
                      </div>
                      <div className="text-right">
                        <p className="text-sm font-semibold tabular-nums text-text">{formatFcfa(promesse.amount)}</p>
                        <StatusBadge status={promesse.status} />
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            ) : null}
          </div>
        ) : null}
      </Card>

      <StudentEditModal
        open={edition.estOuvert}
        onClose={edition.fermer}
        eleve={donneesEleve}
        loading={modifier.isPending}
        onSubmit={enregistrerModification}
      />
    </div>
  )
}
