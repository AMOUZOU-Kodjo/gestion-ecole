import { useEffect, useRef, useState } from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { Card } from '../../../components/ui/Card.jsx'
import { Button } from '../../../components/ui/Button.jsx'
import { FormField } from '../../../components/ui/FormField.jsx'
import { Input } from '../../../components/ui/Input.jsx'
import { MoneyInput } from '../../../components/ui/MoneyInput.jsx'
import { PageHeader } from '../../../components/ui/PageHeader.jsx'
import { StatusBadge } from '../../../components/ui/StatusBadge.jsx'
import { CollectIcon, DownloadIcon, RefreshIcon } from '../../../components/ui/icons.js'
import { messageErreur } from '../../../lib/api/erreur.js'
import { telechargerRecu } from '../../../lib/api/exports.js'
import { formatFcfa } from '../../../lib/format.js'
import { peut } from '../../../lib/permissions.js'
import { useAuth } from '../../../app/auth-context.js'
import { useToast } from '../../../app/toast-context.js'
import { trouverRecuParPaiement } from '../api.js'
import { PaymentMethodSelect } from '../components/PaymentMethodSelect.jsx'
import { StatementSummary } from '../components/StatementSummary.jsx'
import { StudentSearchPicker } from '../components/StudentSearchPicker.jsx'
import { usePayer, useSituationEleve } from '../hooks.js'
import { schemaPaiement } from '../schemas.js'

function genererCleIdempotence() {
  if (typeof crypto !== 'undefined' && crypto.randomUUID) return crypto.randomUUID()
  return `pay_${Date.now()}_${Math.random().toString(16).slice(2)}`
}

function dateHeureLocaleMaintenant() {
  const now = new Date()
  const pad = (n) => String(n).padStart(2, '0')
  return `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}T${pad(now.getHours())}:${pad(now.getMinutes())}`
}

function valeursParDefaut() {
  return {
    amount: null,
    method: '',
    reference: '',
    paid_at: '',
    payer_name: '',
    allow_advance: false,
  }
}

export function CollectPage() {
  const { utilisateur } = useAuth()
  const { notify } = useToast()
  const peutEncaisser = peut(utilisateur, 'collect')

  const [eleve, setEleve] = useState(null)
  const [dernierPaiement, setDernierPaiement] = useState(null)
  const [telechargementEnCours, setTelechargementEnCours] = useState(false)
  const cleIdempotenceRef = useRef(genererCleIdempotence())

  const situation = useSituationEleve(eleve?.id)
  const mutationPaiement = usePayer()

  const {
    register,
    handleSubmit,
    watch,
    setValue,
    reset,
    formState: { errors },
  } = useForm({
    resolver: zodResolver(schemaPaiement),
    defaultValues: { enrollment_id: '', ...valeursParDefaut() },
  })

  const method = watch('method')
  const inscriptionId = watch('enrollment_id')

  const inscriptions = situation.data?.enrollments || situation.data?.active_enrollments || []
  const inscriptionCourante = inscriptions.find((i) => i.id === inscriptionId) || inscriptions[0] || null

  const selectionnerEleve = (choix) => {
    setEleve(choix)
    setDernierPaiement(null)
    reset({ enrollment_id: '', ...valeursParDefaut() })
    cleIdempotenceRef.current = genererCleIdempotence()
  }

  // Si la situation ne renvoie pas d'inscriptions explicites, on tente d'utiliser
  // un champ enrollment_id présent sur le statement (certaines implémentations l'exposent).
  const enrollmentIdFallback = situation.data?.enrollment_id || situation.data?.enrollment?.id || ''
  const enrollmentIdEffectif = inscriptionId || inscriptionCourante?.id || enrollmentIdFallback

  useEffect(() => {
    if (!enrollmentIdEffectif) return
    if (inscriptionId !== enrollmentIdEffectif) {
      setValue('enrollment_id', enrollmentIdEffectif, { shouldValidate: false })
    }
  }, [enrollmentIdEffectif, inscriptionId, setValue])

  const onSubmit = handleSubmit(async (valeurs) => {
    if (!peutEncaisser) return
    const enrollmentId = valeurs.enrollment_id || enrollmentIdEffectif
    if (!enrollmentId) {
      notify('error', "Aucune inscription active n'a été trouvée pour cet élève.")
      return
    }
    const corps = {
      enrollment_id: enrollmentId,
      amount: valeurs.amount,
      method: valeurs.method,
      payer_name: valeurs.payer_name.trim(),
      allow_advance: Boolean(valeurs.allow_advance),
    }
    if (valeurs.reference?.trim()) corps.reference = valeurs.reference.trim()
    if (valeurs.paid_at) corps.paid_at = new Date(valeurs.paid_at).toISOString()

    try {
      const resultat = await mutationPaiement.mutateAsync({
        corps,
        cleIdempotence: cleIdempotenceRef.current,
      })
      setDernierPaiement(resultat)
      notify('success', `Paiement enregistré. Reçu ${resultat.receipt_number || ''}`.trim())
      // Nouvelle clé uniquement après succès pour autoriser une nouvelle tentative.
      cleIdempotenceRef.current = genererCleIdempotence()
      reset({ enrollment_id: enrollmentId, ...valeursParDefaut(), payer_name: valeurs.payer_name })
      situation.refetch()
    } catch (err) {
      notify('error', messageErreur(err, "Impossible d'enregistrer le paiement."))
    }
  })

  const telechargerDernierRecu = async () => {
    if (!dernierPaiement?.id) return
    setTelechargementEnCours(true)
    try {
      const recu = await trouverRecuParPaiement(dernierPaiement.id)
      if (!recu) {
        notify('error', "Le reçu n'a pas encore été retrouvé. Réessayez dans un instant.")
        return
      }
      await telechargerRecu(recu.id, recu.number || 'recu')
    } catch (err) {
      notify('error', messageErreur(err, 'Impossible de télécharger le reçu.'))
    } finally {
      setTelechargementEnCours(false)
    }
  }

  return (
    <div className="flex flex-col gap-6">
      <PageHeader
        title="Encaisser un paiement"
        subtitle="Recherchez un élève, vérifiez sa situation, puis enregistrez l'encaissement."
      />

      {!peutEncaisser ? (
        <div role="alert" className="rounded-box border border-warning bg-surface px-4 py-3 text-sm text-text">
          Vous n'avez pas les droits nécessaires pour encaisser un paiement.
        </div>
      ) : null}

      <div className="grid gap-6 xl:grid-cols-[minmax(0,1fr)_minmax(0,1.1fr)]">
        <Card title="1. Sélectionner l'élève">
          <StudentSearchPicker onSelect={selectionnerEleve} selectedId={eleve?.id} />
          {eleve ? (
            <div className="mt-4 rounded-field border border-border bg-bg px-4 py-3">
              <p className="text-sm font-semibold text-text">
                Élève sélectionné : {eleve.last_name} {eleve.first_name}
              </p>
              <p className="text-xs text-text-muted">Matricule : {eleve.matricule}</p>
            </div>
          ) : null}
        </Card>

        <div className="flex flex-col gap-4">
          <div className="flex items-center justify-between gap-3">
            <h2 className="text-lg font-bold text-text">2. Situation de l'élève</h2>
            {eleve ? (
              <Button variant="ghost" size="sm" icon={RefreshIcon} onClick={() => situation.refetch()}>
                Actualiser
              </Button>
            ) : null}
          </div>
          <StatementSummary
            situation={situation.data}
            chargement={situation.isLoading && Boolean(eleve)}
            erreur={situation.isError ? situation.error : null}
            onReessayer={() => situation.refetch()}
          />
        </div>
      </div>

      <Card title="3. Enregistrer le paiement">
        {!eleve ? (
          <p className="text-sm text-text-muted">Sélectionnez d'abord un élève pour encaisser.</p>
        ) : (
          <form className="flex flex-col gap-4" onSubmit={onSubmit} noValidate>
            {inscriptions.length > 0 ? (
              <FormField label="Inscription" htmlFor="enrollment_id" error={errors.enrollment_id?.message}>
                <select
                  id="enrollment_id"
                  className="select min-h-11 w-full border border-border bg-surface text-base text-text"
                  value={inscriptionId}
                  onChange={(e) => setValue('enrollment_id', e.target.value, { shouldValidate: true })}
                >
                  <option value="">Choisir une inscription</option>
                  {inscriptions.map((ins) => (
                    <option key={ins.id} value={ins.id}>
                      {ins.classroom_name || ins.classroom?.name || 'Inscription'} {ins.academic_year_label ? `— ${ins.academic_year_label}` : ''}
                    </option>
                  ))}
                </select>
              </FormField>
            ) : null}
            {enrollmentIdEffectif ? <input type="hidden" value={enrollmentIdEffectif} readOnly /> : null}
            {!enrollmentIdEffectif && situation.data ? (
              <p role="alert" className="text-sm font-medium text-danger">
                Aucune inscription active détectée pour cet élève. L'encaissement est impossible.
              </p>
            ) : null}

            <div className="grid gap-4 sm:grid-cols-2">
              <MoneyInput
                id="amount"
                label="Montant reçu"
                value={watch('amount')}
                onChange={(valeur) => setValue('amount', valeur, { shouldValidate: true })}
                error={errors.amount?.message}
                placeholder="0"
              />

              <PaymentMethodSelect
                value={method}
                onChange={(valeur) => setValue('method', valeur, { shouldValidate: true })}
                error={errors.method?.message}
              />
            </div>

            {method === 'mobile_money' ? (
              <FormField label="Référence mobile money" htmlFor="reference" error={errors.reference?.message}>
                <Input
                  id="reference"
                  {...register('reference')}
                  placeholder="Ex. TXN123456"
                  invalid={Boolean(errors.reference)}
                />
              </FormField>
            ) : (
              <FormField label="Référence (optionnel)" htmlFor="reference" error={errors.reference?.message}>
                <Input
                  id="reference"
                  {...register('reference')}
                  placeholder="Numéro de reçu bancaire, chèque…"
                  invalid={Boolean(errors.reference)}
                />
              </FormField>
            )}

            <div className="grid gap-4 sm:grid-cols-2">
              <FormField
                label="Date et heure du paiement (optionnel)"
                htmlFor="paid_at"
                hint="Laisser vide pour utiliser l'heure actuelle."
                error={errors.paid_at?.message}
              >
                <Input id="paid_at" type="datetime-local" {...register('paid_at')} max={dateHeureLocaleMaintenant()} />
              </FormField>

              <FormField label="Nom du payeur" htmlFor="payer_name" error={errors.payer_name?.message}>
                <Input
                  id="payer_name"
                  {...register('payer_name')}
                  placeholder="Nom du parent ou du payeur"
                  invalid={Boolean(errors.payer_name)}
                />
              </FormField>
            </div>

            <label className="flex min-h-11 items-start gap-3 rounded-field border border-border bg-bg px-3 py-3 text-sm text-text">
              <input
                type="checkbox"
                className="checkbox checkbox-sm mt-0.5"
                {...register('allow_advance')}
              />
              <span>
                <span className="font-semibold">Autoriser une avance</span>
                <span className="block text-text-muted">
                  À n'utiliser que si le montant dépasse le solde dû et que l'excédent doit rester en crédit.
                </span>
              </span>
            </label>

            <div className="flex flex-wrap items-center gap-3 pt-2">
              <Button type="submit" icon={CollectIcon} loading={mutationPaiement.isPending} disabled={!peutEncaisser}>
                Enregistrer le paiement
              </Button>
              {situation.data ? (
                <p className="text-sm text-text-muted">
                  Solde actuel : <span className="font-semibold text-text">{formatFcfa(situation.data.balance)}</span>
                </p>
              ) : null}
            </div>
          </form>
        )}
      </Card>

      {dernierPaiement ? (
        <Card title="Paiement enregistré">
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <div className="flex flex-col gap-1">
              <p className="text-base font-semibold text-text">
                Reçu {dernierPaiement.receipt_number || '—'}
              </p>
              <p className="text-sm text-text-muted">
                Montant : {formatFcfa(dernierPaiement.amount)} · Statut :{' '}
                <StatusBadge status={dernierPaiement.status || 'valid'} />
              </p>
              {dernierPaiement.unallocated_amount > 0 ? (
                <p className="text-sm text-warning">
                  Avance non imputée : {formatFcfa(dernierPaiement.unallocated_amount)}
                </p>
              ) : null}
            </div>
            <Button
              variant="secondary"
              icon={DownloadIcon}
              onClick={telechargerDernierRecu}
              loading={telechargementEnCours}
            >
              Télécharger le reçu PDF
            </Button>
          </div>
        </Card>
      ) : null}
    </div>
  )
}
