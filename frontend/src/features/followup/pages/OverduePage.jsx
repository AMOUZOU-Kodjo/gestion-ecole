import { useMemo, useState } from 'react'
import { Button } from '../../../components/ui/Button.jsx'
import { Card } from '../../../components/ui/Card.jsx'
import { EmptyState } from '../../../components/ui/EmptyState.jsx'
import { ErrorState } from '../../../components/ui/ErrorState.jsx'
import { PageHeader } from '../../../components/ui/PageHeader.jsx'
import { Skeleton } from '../../../components/ui/Skeleton.jsx'
import { DownloadIcon, MessageIcon, OverdueIcon } from '../../../components/ui/icons.js'
import { useAuth } from '../../../app/auth-context.js'
import { useToast } from '../../../app/toast-context.js'
import { messageErreur } from '../../../lib/api/erreur.js'
import { telechargerImpayes } from '../../../lib/api/exports.js'
import { formatFcfa } from '../../../lib/format.js'
import { peut } from '../../../lib/permissions.js'
import { useAnnees, useClasses, useNiveaux } from '../../../hooks/useReferenceData.js'
import { useReminderTemplates } from '../../../hooks/useReminderTemplates.js'
import { OverdueFilters } from '../components/OverdueFilters.jsx'
import { OverdueList } from '../components/OverdueList.jsx'
import { PrepareReminderModal } from '../components/PrepareReminderModal.jsx'
import { PromiseForm } from '../components/PromiseForm.jsx'
import { PromiseList } from '../components/PromiseList.jsx'
import { ReminderList } from '../components/ReminderList.jsx'
import {
  useClosePromise,
  useCreatePromise,
  useMarkReminderSent,
  useOverdue,
  usePrepareReminders,
  usePromises,
  useReminders,
  useUpdateReminder,
} from '../hooks.js'

const FILTRES_INITIAUX = {
  academic_year_id: '',
  classroom_id: '',
  level_id: '',
  min_days_late: '',
  min_amount: '',
  max_amount: '',
  sort: 'days_late',
  order: 'desc',
}

/** Page des impayés, relances WhatsApp/SMS et promesses de paiement. */
export function OverduePage() {
  const { utilisateur } = useAuth()
  const { notify } = useToast()
  const peutLire = peut(utilisateur, 'readFollowup')
  const peutGerer = peut(utilisateur, 'manageReminders')

  const [filtres, setFiltres] = useState(FILTRES_INITIAUX)
  const [selection, setSelection] = useState(new Set())
  const [modaleRelance, setModaleRelance] = useState(false)
  const [actionRelanceId, setActionRelanceId] = useState(null)
  const [actionPromesseId, setActionPromesseId] = useState(null)

  const paramsImpayes = useMemo(() => {
    const params = { page: 1, page_size: 100, sort: filtres.sort, order: filtres.order }
    if (filtres.academic_year_id) params.academic_year_id = filtres.academic_year_id
    if (filtres.classroom_id) params.classroom_id = filtres.classroom_id
    if (filtres.level_id) params.level_id = filtres.level_id
    if (filtres.min_days_late !== '') params.min_days_late = Number(filtres.min_days_late)
    if (filtres.min_amount !== '') params.min_amount = Number(filtres.min_amount)
    if (filtres.max_amount !== '') params.max_amount = Number(filtres.max_amount)
    return params
  }, [filtres])

  const impayes = useOverdue(paramsImpayes, { enabled: peutLire })
  const relances = useReminders({ page: 1, page_size: 50 })
  const promesses = usePromises({ page: 1, page_size: 50 })
  const annees = useAnnees()
  const niveaux = useNiveaux()
  const classes = useClasses(filtres.academic_year_id || undefined)
  const modeles = useReminderTemplates(false)

  const prepareRelances = usePrepareReminders()
  const marquerEnvoyee = useMarkReminderSent()
  const modifierRelance = useUpdateReminder()
  const creerPromesse = useCreatePromise()
  const clorePromesse = useClosePromise()

  const lignes = useMemo(() => impayes.data?.items ?? [], [impayes.data])
  const lignesRelances = relances.data?.items ?? []
  const lignesPromesses = promesses.data?.items ?? []

  const elevesOptions = useMemo(() => {
    const map = new Map()
    for (const ligne of lignes) {
      if (!map.has(ligne.student_id)) {
        map.set(ligne.student_id, { value: ligne.student_id, label: `${ligne.student_name} (${ligne.matricule})` })
      }
    }
    return [...map.values()]
  }, [lignes])

  const toutSelectionne = lignes.length > 0 && lignes.every((l) => selection.has(l.student_id))

  const changerFiltre = (nom, valeur) => {
    setFiltres((prev) => {
      const suivant = { ...prev, [nom]: valeur }
      if (nom === 'academic_year_id') suivant.classroom_id = ''
      return suivant
    })
    setSelection(new Set())
  }

  const basculerSelection = (studentId) => {
    setSelection((prev) => {
      const suivant = new Set(prev)
      if (suivant.has(studentId)) suivant.delete(studentId)
      else suivant.add(studentId)
      return suivant
    })
  }

  const basculerTout = () => {
    setSelection((prev) => {
      const tous = lignes.every((l) => prev.has(l.student_id))
      if (tous) return new Set()
      return new Set(lignes.map((l) => l.student_id))
    })
  }

  const exporter = async (format) => {
    try {
      await telechargerImpayes(format, paramsImpayes)
      notify('success', `Export ${format.toUpperCase()} lancé.`)
    } catch (erreur) {
      notify('error', messageErreur(erreur, "Impossible d'exporter les impayés."))
    }
  }

  const onPreparerRelances = async (valeurs) => {
    const corps = { ...valeurs }
    if (selection.size > 0) corps.student_ids = [...selection]
    try {
      const resultat = await prepareRelances.mutateAsync(corps)
      notify('success', `${resultat.length} relance(s) préparée(s).`)
      setModaleRelance(false)
      setSelection(new Set())
    } catch (erreur) {
      notify('error', messageErreur(erreur, 'Impossible de préparer les relances.'))
    }
  }

  const onMarquerEnvoyee = async (id) => {
    setActionRelanceId(id)
    try {
      await marquerEnvoyee.mutateAsync(id)
      notify('success', 'Relance marquée comme envoyée.')
    } catch (erreur) {
      notify('error', messageErreur(erreur, 'Impossible de marquer la relance.'))
    } finally {
      setActionRelanceId(null)
    }
  }

  const onModifierRelance = async (id, corps) => {
    setActionRelanceId(id)
    try {
      await modifierRelance.mutateAsync({ id, ...corps })
      notify('success', 'Brouillon mis à jour.')
    } catch (erreur) {
      notify('error', messageErreur(erreur, 'Impossible de modifier le brouillon.'))
      throw erreur
    } finally {
      setActionRelanceId(null)
    }
  }

  const onCopier = async (texte) => {
    try {
      await navigator.clipboard.writeText(texte)
      notify('success', 'Message copié.')
    } catch {
      notify('error', 'Copie impossible. Sélectionnez le texte manuellement.')
    }
  }

  const onCreerPromesse = async (valeurs) => {
    try {
      await creerPromesse.mutateAsync(valeurs)
      notify('success', 'Promesse enregistrée.')
    } catch (erreur) {
      notify('error', messageErreur(erreur, "Impossible d'enregistrer la promesse."))
    }
  }

  const onClorePromesse = async (id, status) => {
    setActionPromesseId(id)
    try {
      await clorePromesse.mutateAsync({ id, status })
      notify('success', status === 'fulfilled' ? 'Promesse marquée honorée.' : 'Promesse annulée.')
    } catch (erreur) {
      notify('error', messageErreur(erreur, 'Impossible de clôturer la promesse.'))
    } finally {
      setActionPromesseId(null)
    }
  }

  if (!peutLire) {
    return <EmptyState title="Accès non disponible" description="Votre rôle ne permet pas de consulter les impayés." icon={OverdueIcon} />
  }

  const soldeVisible = lignes.reduce((somme, ligne) => somme + ligne.balance, 0)

  return (
    <div className="space-y-6">
      <PageHeader
        title="Impayés et relances"
        subtitle="Suivez les échéances en retard, préparez des relances et enregistrez les promesses de paiement."
        actions={
          <>
            <Button variant="secondary" icon={DownloadIcon} onClick={() => exporter('csv')}>CSV</Button>
            <Button variant="secondary" icon={DownloadIcon} onClick={() => exporter('xlsx')}>XLSX</Button>
            <Button variant="secondary" icon={DownloadIcon} onClick={() => exporter('pdf')}>PDF</Button>
            {peutGerer ? (
              <Button icon={MessageIcon} onClick={() => setModaleRelance(true)}>
                Préparer des relances
              </Button>
            ) : null}
          </>
        }
      />

      <Card title="Filtres">
        <OverdueFilters
          valeurs={filtres}
          onChange={changerFiltre}
          onReset={() => { setFiltres(FILTRES_INITIAUX); setSelection(new Set()) }}
          annees={annees.data?.items ?? []}
          classes={(classes.data?.items ?? []).filter((c) => !filtres.level_id || c.level_id === filtres.level_id)}
          niveaux={niveaux.data?.items ?? []}
        />
      </Card>

      <Card
        title="Échéances en retard"
        actions={
          <p className="text-sm text-text-muted">
            {impayes.data?.total ?? 0} ligne(s) · solde visible : <span className="font-semibold tabular-nums text-text">{formatFcfa(soldeVisible)}</span>
          </p>
        }
      >
        {impayes.isLoading ? <Skeleton lignes={6} /> : null}
        {impayes.isError ? <ErrorState message={messageErreur(impayes.error)} onRetry={() => impayes.refetch()} /> : null}
        {!impayes.isLoading && !impayes.isError && lignes.length === 0 ? (
          <EmptyState title="Aucun impayé trouvé" description="Ajustez les filtres ou vérifiez les échéances." icon={OverdueIcon} />
        ) : null}
        {!impayes.isLoading && !impayes.isError && lignes.length > 0 ? (
          <OverdueList
            lignes={lignes}
            selection={selection}
            onToggle={basculerSelection}
            onToggleTout={basculerTout}
            toutSelectionne={toutSelectionne}
          />
        ) : null}
      </Card>

      {relances.isError ? <ErrorState message={messageErreur(relances.error)} onRetry={() => relances.refetch()} /> : null}
      {relances.isLoading ? <Skeleton lignes={4} /> : (
        <ReminderList
          relances={lignesRelances}
          peutGerer={peutGerer}
          onMarquerEnvoyee={onMarquerEnvoyee}
          onModifier={onModifierRelance}
          chargementId={actionRelanceId}
          onCopier={onCopier}
        />
      )}

      <div className="grid gap-6 xl:grid-cols-2">
        <Card title="Nouvelle promesse" >
          <PromiseForm
            eleves={elevesOptions}
            onSubmit={onCreerPromesse}
            loading={creerPromesse.isPending}
            peutGerer={peutGerer}
          />
          {elevesOptions.length === 0 ? (
            <p className="mt-3 text-xs text-text-muted">La liste des élèves provient des impayés affichés. Ajustez les filtres pour trouver un élève.</p>
          ) : null}
        </Card>

        {promesses.isLoading ? <Skeleton lignes={4} /> : promesses.isError ? (
          <ErrorState message={messageErreur(promesses.error)} onRetry={() => promesses.refetch()} />
        ) : (
          <PromiseList
            promesses={lignesPromesses}
            peutGerer={peutGerer}
            onClore={onClorePromesse}
            chargementId={actionPromesseId}
          />
        )}
      </div>

      <PrepareReminderModal
        open={modaleRelance}
        onClose={() => setModaleRelance(false)}
        onSubmit={onPreparerRelances}
        loading={prepareRelances.isPending}
        modeles={modeles.data ?? []}
        nbSelectionnes={selection.size}
        filtres={filtres}
      />
    </div>
  )
}
