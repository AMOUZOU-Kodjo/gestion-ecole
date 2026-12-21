import { useMemo, useState } from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { useAuth } from '../../../app/auth-context.js'
import { useToast } from '../../../app/toast-context.js'
import { Button } from '../../../components/ui/Button.jsx'
import { Card } from '../../../components/ui/Card.jsx'
import { EmptyState } from '../../../components/ui/EmptyState.jsx'
import { ErrorState } from '../../../components/ui/ErrorState.jsx'
import { FormField } from '../../../components/ui/FormField.jsx'
import { Input } from '../../../components/ui/Input.jsx'
import { Modal } from '../../../components/ui/Modal.jsx'
import { PageHeader } from '../../../components/ui/PageHeader.jsx'
import { Pagination } from '../../../components/ui/Pagination.jsx'
import { SearchInput } from '../../../components/ui/SearchInput.jsx'
import { Select } from '../../../components/ui/Select.jsx'
import { Skeleton } from '../../../components/ui/Skeleton.jsx'
import { StatusBadge } from '../../../components/ui/StatusBadge.jsx'
import { FeesIcon, PlusIcon } from '../../../components/ui/icons.js'
import { useDebounce } from '../../../hooks/useDebounce.js'
import { useDisclosure } from '../../../hooks/useDisclosure.js'
import { useAnnees, useClasses, useNiveaux, useTypesFrais } from '../../../hooks/useReferenceData.js'
import { messageErreur } from '../../../lib/api/erreur.js'
import { formatDateFr, formatFcfa } from '../../../lib/format.js'
import { peut } from '../../../lib/permissions.js'
import { FeeScheduleForm } from '../components/FeeScheduleForm.jsx'
import { FeeTypeForm } from '../components/FeeTypeForm.jsx'
import {
  useBaremes,
  useCreerBareme,
  useCreerRemise,
  useCreerTypeFrais,
  useEcheances,
  useGenererFrais,
  useInscriptionsEleve,
  useRechercheElevesFrais,
  useRemises,
} from '../hooks.js'

const PAGE_SIZE = 20

const schemaRemise = z.object({
  kind: z.enum(['amount', 'percent'], { message: 'Choisissez un type de remise.' }),
  value: z.coerce.number().int().min(1, 'La valeur doit être supérieure à 0.'),
  reason: z.string().trim().min(1, 'Le motif est obligatoire.').max(500, 'Le motif est trop long.'),
})

/** Page de gestion des types de frais, barèmes et échéances. */
export function FeesPage() {
  const { utilisateur } = useAuth()
  const { notify } = useToast()
  const peutGerer = peut(utilisateur, 'manageFees')
  const modalType = useDisclosure(false)
  const modalBareme = useDisclosure(false)
  const [page, setPage] = useState(1)

  const typesFrais = useTypesFrais()
  const annees = useAnnees()
  const niveaux = useNiveaux()
  const classes = useClasses()
  const baremes = useBaremes({ page, page_size: PAGE_SIZE })
  const creerType = useCreerTypeFrais()
  const creerBareme = useCreerBareme()

  const [recherche, setRecherche] = useState('')
  const rechercheDifferee = useDebounce(recherche, 350)
  const rechercheEleves = useRechercheElevesFrais(rechercheDifferee)
  const [eleveSelectionne, setEleveSelectionne] = useState(null)
  const [inscriptionId, setInscriptionId] = useState('')
  const inscriptions = useInscriptionsEleve(eleveSelectionne?.id)
  const echeances = useEcheances(inscriptionId || undefined)
  const remises = useRemises(inscriptionId || undefined)
  const generer = useGenererFrais()
  const creerRemise = useCreerRemise()

  const formulaireRemise = useForm({
    resolver: zodResolver(schemaRemise),
    defaultValues: { kind: 'amount', value: 1, reason: '' },
  })

  const libelles = useMemo(() => {
    const anneesMap = new Map((annees.data?.items || []).map((a) => [a.id, a.label]))
    const niveauxMap = new Map((niveaux.data?.items || []).map((n) => [n.id, n.name]))
    const typesMap = new Map((typesFrais.data?.items || []).map((t) => [t.id, `${t.name} (${t.code})`]))
    const classesMap = new Map((classes.data?.items || []).map((c) => [c.id, c.name]))
    return { anneesMap, niveauxMap, typesMap, classesMap }
  }, [annees.data, niveaux.data, typesFrais.data, classes.data])

  const soumettreType = async (donnees) => {
    try {
      await creerType.mutateAsync(donnees)
      notify('success', 'Type de frais créé.')
      modalType.fermer()
    } catch (erreur) {
      notify('error', messageErreur(erreur))
    }
  }

  const soumettreBareme = async (donnees) => {
    try {
      await creerBareme.mutateAsync(donnees)
      notify('success', 'Barème créé.')
      modalBareme.fermer()
      setPage(1)
    } catch (erreur) {
      notify('error', messageErreur(erreur))
    }
  }

  const lancerGeneration = async () => {
    if (!inscriptionId) return
    try {
      const rapport = await generer.mutateAsync(inscriptionId)
      notify('success', `${rapport.created} échéance(s) générée(s) (${rapport.total} au total).`)
    } catch (erreur) {
      notify('error', messageErreur(erreur))
    }
  }

  const soumettreRemise = async (donnees) => {
    if (!inscriptionId) return
    try {
      await creerRemise.mutateAsync({ enrollmentId: inscriptionId, corps: donnees })
      notify('success', 'Remise enregistrée.')
      formulaireRemise.reset({ kind: 'amount', value: 1, reason: '' })
    } catch (erreur) {
      notify('error', messageErreur(erreur))
    }
  }

  const lignesBaremes = baremes.data?.items || []
  const lignesEleves = rechercheEleves.data?.items || []
  const lignesInscriptions = inscriptions.data?.items || []
  const lignesEcheances = echeances.data?.items || []
  const lignesRemises = remises.data?.items || []

  return (
    <div className="flex flex-col gap-5">
      <PageHeader
        title="Frais et barèmes"
        subtitle="Définissez les types de frais, les barèmes par niveau et générez les échéances."
        actions={
          peutGerer ? (
            <>
              <Button variant="secondary" icon={PlusIcon} onClick={modalType.ouvrir}>Type de frais</Button>
              <Button icon={PlusIcon} onClick={modalBareme.ouvrir}>Nouveau barème</Button>
            </>
          ) : null
        }
      />

      <Card title="Types de frais">
        {typesFrais.isLoading ? <Skeleton lignes={3} /> : null}
        {typesFrais.isError ? <ErrorState message={messageErreur(typesFrais.error)} onRetry={() => typesFrais.refetch()} /> : null}
        {!typesFrais.isLoading && !typesFrais.isError && (typesFrais.data?.items || []).length === 0 ? (
          <EmptyState icon={FeesIcon} title="Aucun type de frais" description="Créez un type (scolarité, cantine, transport…) avant un barème." />
        ) : null}
        {!typesFrais.isLoading && !typesFrais.isError && (typesFrais.data?.items || []).length > 0 ? (
          <ul className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
            {(typesFrais.data.items || []).map((type) => (
              <li key={type.id} className="rounded-field border border-border bg-bg px-3 py-2">
                <p className="text-sm font-semibold text-text">{type.name}</p>
                <p className="font-mono text-xs text-text-muted">{type.code}</p>
              </li>
            ))}
          </ul>
        ) : null}
      </Card>

      <Card title="Barèmes">
        {baremes.isLoading ? <Skeleton lignes={5} /> : null}
        {baremes.isError ? <ErrorState message={messageErreur(baremes.error)} onRetry={() => baremes.refetch()} /> : null}
        {!baremes.isLoading && !baremes.isError && lignesBaremes.length === 0 ? (
          <EmptyState icon={FeesIcon} title="Aucun barème" description="Créez un barème pour un niveau et une année scolaire." />
        ) : null}
        {!baremes.isLoading && !baremes.isError && lignesBaremes.length > 0 ? (
          <div className="flex flex-col gap-3">
            {lignesBaremes.map((bareme) => (
              <article key={bareme.id} className="rounded-box border border-border bg-bg p-4">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <p className="text-base font-bold text-text">{libelles.typesMap.get(bareme.fee_type_id) || 'Type de frais'}</p>
                    <p className="text-sm text-text-muted">
                      {libelles.niveauxMap.get(bareme.level_id) || 'Niveau'} · {libelles.anneesMap.get(bareme.academic_year_id) || 'Année'}
                    </p>
                  </div>
                  <p className="text-base font-bold tabular-nums text-text">{formatFcfa(bareme.total_amount)}</p>
                </div>
                <div className="mt-3 overflow-x-auto">
                  <table className="w-full text-sm">
                    <thead>
                      <tr className="border-b border-border text-left text-xs uppercase text-text-muted">
                        <th className="py-1 pr-3">Rang</th>
                        <th className="py-1 pr-3">Échéance</th>
                        <th className="py-1 text-right">Montant</th>
                      </tr>
                    </thead>
                    <tbody>
                      {(bareme.lines || []).map((ligne) => (
                        <tr key={ligne.id || `${ligne.rank}-${ligne.due_date}`} className="border-b border-border last:border-0">
                          <td className="py-2 pr-3 tabular-nums">{ligne.rank}</td>
                          <td className="py-2 pr-3">{formatDateFr(ligne.due_date)}</td>
                          <td className="py-2 text-right tabular-nums">{formatFcfa(ligne.amount)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </article>
            ))}
            <Pagination page={page} pageSize={PAGE_SIZE} total={baremes.data?.total || 0} onChange={setPage} />
          </div>
        ) : null}
      </Card>

      <Card title="Générer les frais d'un élève">
        <div className="grid gap-4 lg:grid-cols-2">
          <div className="flex flex-col gap-3">
            <SearchInput value={recherche} onChange={setRecherche} label="Rechercher un élève" placeholder="Nom ou matricule…" />
            {rechercheDifferee.trim().length > 0 && rechercheDifferee.trim().length < 2 ? (
              <p className="text-sm text-text-muted">Saisissez au moins 2 caractères.</p>
            ) : null}
            {rechercheEleves.isLoading ? <Skeleton lignes={2} /> : null}
            {rechercheEleves.isError ? <p className="text-sm text-danger">{messageErreur(rechercheEleves.error)}</p> : null}
            {lignesEleves.length > 0 ? (
              <ul className="divide-y divide-border rounded-box border border-border">
                {lignesEleves.map((eleve) => (
                  <li key={eleve.id}>
                    <button
                      type="button"
                      className={`flex w-full items-center justify-between gap-3 px-3 py-2 text-left hover:bg-primary-soft ${eleveSelectionne?.id === eleve.id ? 'bg-primary-soft' : ''}`}
                      onClick={() => { setEleveSelectionne(eleve); setInscriptionId('') }}
                    >
                      <span className="text-sm font-semibold text-text">{eleve.last_name} {eleve.first_name}</span>
                      <span className="font-mono text-xs text-text-muted">{eleve.matricule}</span>
                    </button>
                  </li>
                ))}
              </ul>
            ) : null}
          </div>

          <div className="flex flex-col gap-3">
            {eleveSelectionne ? (
              <p className="text-sm text-text-muted">Élève sélectionné : <span className="font-semibold text-text">{eleveSelectionne.last_name} {eleveSelectionne.first_name}</span></p>
            ) : (
              <p className="text-sm text-text-muted">Sélectionnez un élève pour voir ses inscriptions.</p>
            )}
            <FormField label="Inscription" htmlFor="fee-enrollment">
              <Select
                id="fee-enrollment"
                value={inscriptionId}
                onChange={(e) => setInscriptionId(e.target.value)}
                placeholder={eleveSelectionne ? 'Choisir une inscription' : "Choisir d'abord un élève"}
                options={lignesInscriptions.map((inscription) => ({
                  value: inscription.id,
                  label: `${libelles.classesMap.get(inscription.classroom_id) || 'Classe'} · ${libelles.anneesMap.get(inscription.academic_year_id) || inscription.academic_year_id}`,
                }))}
                disabled={!eleveSelectionne || inscriptions.isLoading}
              />
            </FormField>
            {peutGerer ? (
              <div className="flex flex-wrap gap-2">
                <Button onClick={lancerGeneration} loading={generer.isPending} disabled={!inscriptionId}>
                  Générer les frais
                </Button>
              </div>
            ) : null}
          </div>
        </div>

        {inscriptionId ? (
          <div className="mt-6 grid gap-5 lg:grid-cols-2">
            <div>
              <h3 className="mb-2 text-base font-bold text-text">Échéances</h3>
              {echeances.isLoading ? <Skeleton lignes={3} /> : null}
              {echeances.isError ? <ErrorState message={messageErreur(echeances.error)} onRetry={() => echeances.refetch()} /> : null}
              {!echeances.isLoading && !echeances.isError && lignesEcheances.length === 0 ? (
                <EmptyState title="Aucune échéance" description="Générez les frais pour cette inscription." />
              ) : null}
              {lignesEcheances.length > 0 ? (
                <div className="overflow-x-auto">
                  <table className="w-full text-sm">
                    <thead>
                      <tr className="border-b border-border text-left text-xs uppercase text-text-muted">
                        <th className="py-2 pr-3">Libellé</th>
                        <th className="py-2 pr-3">Échéance</th>
                        <th className="py-2 pr-3 text-right">Dû</th>
                        <th className="py-2 pr-3 text-right">Payé</th>
                        <th className="py-2">Statut</th>
                      </tr>
                    </thead>
                    <tbody>
                      {lignesEcheances.map((frais) => (
                        <tr key={frais.id} className="border-b border-border last:border-0">
                          <td className="py-2 pr-3">{frais.label}</td>
                          <td className="py-2 pr-3">{formatDateFr(frais.due_date)}</td>
                          <td className="py-2 pr-3 text-right tabular-nums">{formatFcfa(frais.amount_due - frais.discount_amount)}</td>
                          <td className="py-2 pr-3 text-right tabular-nums">{formatFcfa(frais.amount_paid)}</td>
                          <td className="py-2"><StatusBadge status={frais.status} /></td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ) : null}
            </div>

            <div>
              <h3 className="mb-2 text-base font-bold text-text">Remises</h3>
              {remises.isLoading ? <Skeleton lignes={2} /> : null}
              {!remises.isLoading && lignesRemises.length === 0 ? (
                <p className="text-sm text-text-muted">Aucune remise enregistrée.</p>
              ) : null}
              {lignesRemises.length > 0 ? (
                <ul className="mb-4 flex flex-col gap-2">
                  {lignesRemises.map((remise) => (
                    <li key={remise.id} className="rounded-field border border-border bg-bg px-3 py-2 text-sm">
                      <span className="font-semibold text-text">
                        {remise.kind === 'percent' ? `${remise.value} %` : formatFcfa(remise.value)}
                      </span>
                      <span className="text-text-muted"> — {remise.reason}</span>
                    </li>
                  ))}
                </ul>
              ) : null}

              {peut(utilisateur, 'manageFees') && utilisateur?.role === 'director' ? (
                <form onSubmit={formulaireRemise.handleSubmit(soumettreRemise)} className="flex flex-col gap-3 rounded-box border border-border p-3" noValidate>
                  <p className="text-sm font-semibold text-text">Ajouter une remise</p>
                  <p className="text-xs text-text-muted">Réservé au directeur. Le serveur applique la règle de répartition.</p>
                  <FormField label="Type" htmlFor="discount-kind" error={formulaireRemise.formState.errors.kind?.message}>
                    <Select id="discount-kind" options={[{ value: 'amount', label: 'Montant fixe (FCFA)' }, { value: 'percent', label: 'Pourcentage (%)' }]} {...formulaireRemise.register('kind')} />
                  </FormField>
                  <FormField label="Valeur" htmlFor="discount-value" error={formulaireRemise.formState.errors.value?.message}>
                    <Input id="discount-value" type="number" min="1" step="1" inputMode="numeric" {...formulaireRemise.register('value', { valueAsNumber: true })} />
                  </FormField>
                  <FormField label="Motif" htmlFor="discount-reason" error={formulaireRemise.formState.errors.reason?.message}>
                    <Input id="discount-reason" {...formulaireRemise.register('reason')} />
                  </FormField>
                  <div>
                    <Button type="submit" variant="secondary" loading={creerRemise.isPending}>Enregistrer la remise</Button>
                  </div>
                </form>
              ) : (
                <p className="text-xs text-text-muted">La création de remise est réservée au directeur.</p>
              )}
            </div>
          </div>
        ) : null}
      </Card>

      <Modal open={modalType.estOuvert} onClose={modalType.fermer} title="Nouveau type de frais">
        <FeeTypeForm onSubmit={soumettreType} loading={creerType.isPending} />
      </Modal>

      <Modal open={modalBareme.estOuvert} onClose={modalBareme.fermer} title="Nouveau barème" size="lg">
        <FeeScheduleForm onSubmit={soumettreBareme} loading={creerBareme.isPending} />
      </Modal>
    </div>
  )
}
