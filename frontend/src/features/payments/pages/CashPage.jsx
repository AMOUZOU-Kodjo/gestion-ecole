import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { Card } from '../../../components/ui/Card.jsx'
import { Button } from '../../../components/ui/Button.jsx'
import { EmptyState } from '../../../components/ui/EmptyState.jsx'
import { ErrorState } from '../../../components/ui/ErrorState.jsx'
import { FormField } from '../../../components/ui/FormField.jsx'
import { Input } from '../../../components/ui/Input.jsx'
import { MoneyInput } from '../../../components/ui/MoneyInput.jsx'
import { PageHeader } from '../../../components/ui/PageHeader.jsx'
import { Pagination } from '../../../components/ui/Pagination.jsx'
import { ResponsiveTable } from '../../../components/ui/ResponsiveTable.jsx'
import { Skeleton } from '../../../components/ui/Skeleton.jsx'
import { StatusBadge } from '../../../components/ui/StatusBadge.jsx'
import { CheckIcon, PlusIcon, ReportsIcon } from '../../../components/ui/icons.js'
import { messageErreur } from '../../../lib/api/erreur.js'
import { formatDateFr, formatFcfa } from '../../../lib/format.js'
import { peut } from '../../../lib/permissions.js'
import { useAuth } from '../../../app/auth-context.js'
import { useToast } from '../../../app/toast-context.js'
import { telechargerMouvementsCaisse } from '../api.js'
import {
  useApprouverCloture,
  useClotures,
  useCreerCloture,
  useCreerMouvementCaisse,
  useMouvementsCaisse,
  useResumeCaisse,
} from '../hooks.js'
import { schemaCloture, schemaMouvementCaisse } from '../schemas.js'

const TAILLE_PAGE = 20

function aujourdhuiIso() {
  const d = new Date()
  const pad = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`
}

const MOYENS = [
  { cle: 'cash', libelle: 'Espèces' },
  { cle: 'mobile_money', libelle: 'Mobile money' },
  { cle: 'bank', libelle: 'Banque' },
  { cle: 'cheque', libelle: 'Chèque' },
]

function MontantsParMoyen({ montants }) {
  if (!montants) return <span className="text-text-muted">—</span>
  return (
    <div className="flex flex-col gap-1 text-sm">
      {MOYENS.map((m) => (
        <div key={m.cle} className="flex justify-between gap-4">
          <span className="text-text-muted">{m.libelle}</span>
          <span className="tabular-nums">{formatFcfa(montants[m.cle] ?? 0)}</span>
        </div>
      ))}
    </div>
  )
}

export function CashPage() {
  const { utilisateur } = useAuth()
  const { notify } = useToast()
  const peutGererCaisse = peut(utilisateur, 'manageCash')
  const estDirecteur = utilisateur?.role === 'director'

  const [page, setPage] = useState(1)
  const [pageMvt, setPageMvt] = useState(1)
  const [approbationId, setApprobationId] = useState(null)

  const clotures = useClotures({ page, page_size: TAILLE_PAGE })
  const creer = useCreerCloture()
  const approuver = useApprouverCloture()

  const mouvements = useMouvementsCaisse({ page: pageMvt, page_size: TAILLE_PAGE })
  const resume = useResumeCaisse()
  const creerMouvement = useCreerMouvementCaisse()

  const { register, handleSubmit, watch, setValue, reset, formState: { errors } } = useForm({
    resolver: zodResolver(schemaCloture),
    defaultValues: { closing_date: aujourdhuiIso(), counted_cash: 0, counted_mobile_money: 0, counted_bank: 0, counted_cheque: 0 },
  })

  const formMvt = useForm({
    resolver: zodResolver(schemaMouvementCaisse),
    defaultValues: { direction: 'out', amount: undefined, category: '', reason: '', happened_at: '', payment_id: '', note: '' },
  })

  const soumettre = handleSubmit(async (valeurs) => {
    try {
      await creer.mutateAsync(valeurs)
      notify('success', 'La clôture de caisse a été enregistrée.')
      reset({ closing_date: aujourdhuiIso(), counted_cash: 0, counted_mobile_money: 0, counted_bank: 0, counted_cheque: 0 })
    } catch (err) {
      notify('error', messageErreur(err, "Impossible d'enregistrer la clôture."))
    }
  })

  const soumettreMouvement = formMvt.handleSubmit(async (valeurs) => {
    try {
      await creerMouvement.mutateAsync({
        ...valeurs,
        happened_at: valeurs.happened_at || undefined,
        payment_id: valeurs.payment_id || undefined,
        note: valeurs.note || undefined,
      })
      notify('success', 'Mouvement de caisse enregistré.')
      formMvt.reset({ direction: 'out', amount: undefined, category: '', reason: '', happened_at: '', payment_id: '', note: '' })
      setPageMvt(1)
    } catch (err) {
      notify('error', messageErreur(err, "Impossible d'enregistrer le mouvement."))
    }
  })

  const exporter = async (format) => {
    try {
      const { blob, filename } = await telechargerMouvementsCaisse(format)
      const url = URL.createObjectURL(blob)
      const a = document.createElement('a')
      a.href = url
      a.download = filename || `caisse-mouvements.${format}`
      a.click()
      URL.revokeObjectURL(url)
    } catch (err) {
      notify('error', messageErreur(err, "Impossible d'exporter la caisse."))
    }
  }

  const confirmerApprobation = async (id) => {
    setApprobationId(id)
    try {
      await approuver.mutateAsync(id)
      notify('success', 'La clôture a été approuvée.')
    } catch (err) {
      notify('error', messageErreur(err, "Impossible d'approuver la clôture."))
    } finally {
      setApprobationId(null)
    }
  }

  const colonnes = [
    { key: 'closing_date', header: 'Date', render: (c) => formatDateFr(c.closing_date) },
    { key: 'status', header: 'Statut', render: (c) => <StatusBadge status={c.status} /> },
    { key: 'expected', header: 'Attendu', render: (c) => <MontantsParMoyen montants={c.expected_amounts} /> },
    { key: 'counted', header: 'Compté', render: (c) => <MontantsParMoyen montants={c.counted_amounts} /> },
    { key: 'difference', header: 'Écart', render: (c) => <MontantsParMoyen montants={c.difference_amounts} /> },
    {
      key: 'actions',
      header: 'Actions',
      align: 'right',
      render: (c) =>
        estDirecteur && c.status === 'open' ? (
          <Button size="sm" variant="secondary" icon={CheckIcon} onClick={() => confirmerApprobation(c.id)} loading={approbationId === c.id}>Approuver</Button>
        ) : (
          <span className="text-sm text-text-muted">—</span>
        ),
    },
  ]

  const colonnesMvt = [
    { key: 'happened_at', header: 'Date', render: (m) => formatDateFr(m.happened_at) },
    { key: 'direction', header: 'Sens', render: (m) => <StatusBadge status={m.direction === 'in' ? 'paid' : 'cancelled'} label={m.direction === 'in' ? 'Entrée' : 'Sortie'} /> },
    { key: 'category', header: 'Catégorie', render: (m) => m.category },
    { key: 'reason', header: 'Motif', render: (m) => m.reason },
    { key: 'amount', header: 'Montant', align: 'right', render: (m) => <span className={m.direction === 'in' ? 'text-success font-medium' : 'text-danger font-medium'}>{m.direction === 'in' ? '+' : '-'}{formatFcfa(m.amount)}</span> },
    { key: 'user', header: 'Utilisateur', render: (m) => m.recorded_by_name || '—' },
    { key: 'payment', header: 'Lien encaissement', render: (m) => m.payment_id ? <span className="text-xs text-text-muted">{String(m.payment_id).slice(0, 8)}…</span> : '—' },
  ]

  const items = clotures.data?.items || []
  const itemsMvt = mouvements.data?.items || []
  const s = resume.data

  return (
    <div className="flex flex-col gap-6">
      <PageHeader title="Caisse" subtitle="Mouvements de caisse (entrées/sorties) et clôtures journalières." actions={
        <div className="flex gap-2">
          <Button variant="secondary" icon={ReportsIcon} onClick={() => exporter('csv')}>Export CSV</Button>
          <Button variant="secondary" icon={ReportsIcon} onClick={() => exporter('xlsx')}>Export Excel</Button>
          <Button variant="secondary" icon={ReportsIcon} onClick={() => exporter('pdf')}>Export PDF</Button>
        </div>
      } />

      <div className="grid gap-4 sm:grid-cols-3">
        <Card title="Entrées">{resume.isLoading ? <Skeleton lignes={1} /> : <p className="text-2xl font-semibold text-success">{formatFcfa(s?.total_in ?? 0)}</p>}</Card>
        <Card title="Sorties">{resume.isLoading ? <Skeleton lignes={1} /> : <p className="text-2xl font-semibold text-danger">{formatFcfa(s?.total_out ?? 0)}</p>}</Card>
        <Card title="Solde caisse">{resume.isLoading ? <Skeleton lignes={1} /> : <p className="text-2xl font-semibold text-text">{formatFcfa(s?.balance ?? 0)}</p>}</Card>
      </div>

      {peutGererCaisse ? (
        <Card title="Nouveau mouvement">
          <form className="flex flex-col gap-4" onSubmit={soumettreMouvement} noValidate>
            <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
              <FormField label="Sens" htmlFor="direction" error={formMvt.formState.errors.direction?.message}>
                <select id="direction" className="w-full rounded-lg border border-border bg-surface px-3 py-2 text-sm" {...formMvt.register('direction')}>
                  <option value="in">Entrée</option>
                  <option value="out">Sortie</option>
                </select>
              </FormField>
              <MoneyInput id="amount" label="Montant" value={formMvt.watch('amount')} onChange={(v) => formMvt.setValue('amount', v, { shouldValidate: true })} error={formMvt.formState.errors.amount?.message} />
              <FormField label="Catégorie" htmlFor="category" error={formMvt.formState.errors.category?.message}>
                <Input id="category" placeholder="Ex. Fournitures, Loyer, Transport..." {...formMvt.register('category')} invalid={Boolean(formMvt.formState.errors.category)} />
              </FormField>
              <FormField label="Date" htmlFor="happened_at" hint="Optionnel (par défaut maintenant)">
                <Input id="happened_at" type="datetime-local" {...formMvt.register('happened_at')} />
              </FormField>
            </div>
            <div className="grid gap-4 sm:grid-cols-2">
              <FormField label="Motif" htmlFor="reason" error={formMvt.formState.errors.reason?.message}>
                <Input id="reason" placeholder="Décrivez le mouvement" {...formMvt.register('reason')} invalid={Boolean(formMvt.formState.errors.reason)} />
              </FormField>
              <FormField label="Lien encaissement (ID, optionnel)" htmlFor="payment_id" error={formMvt.formState.errors.payment_id?.message}>
                <Input id="payment_id" placeholder="UUID du paiement (optionnel)" {...formMvt.register('payment_id')} />
              </FormField>
            </div>
            <FormField label="Note" htmlFor="note">
              <Input id="note" placeholder="Note interne (optionnel)" {...formMvt.register('note')} />
            </FormField>
            <div><Button type="submit" icon={PlusIcon} loading={creerMouvement.isPending}>Enregistrer le mouvement</Button></div>
          </form>
        </Card>
      ) : null}

      <Card title="Mouvements de caisse">
        {mouvements.isLoading ? <Skeleton lignes={5} /> : null}
        {mouvements.isError ? <ErrorState message={messageErreur(mouvements.error)} onRetry={() => mouvements.refetch()} /> : null}
        {!mouvements.isLoading && !mouvements.isError && itemsMvt.length === 0 ? (
          <EmptyState title="Aucun mouvement" description="Les entrées et sorties de caisse apparaîtront ici." />
        ) : null}
        {!mouvements.isLoading && !mouvements.isError && itemsMvt.length > 0 ? (
          <>
            <ResponsiveTable columns={colonnesMvt} rows={itemsMvt} getKey={(m) => m.id} caption="Mouvements de caisse" />
            <Pagination page={pageMvt} pageSize={TAILLE_PAGE} total={mouvements.data?.total ?? 0} onPageChange={setPageMvt} />
          </>
        ) : null}
      </Card>

      {peutGererCaisse ? (
        <Card title="Nouvelle clôture journalière">
          <form className="flex flex-col gap-4" onSubmit={soumettre} noValidate>
            <div className="max-w-xs">
              <FormField label="Date de clôture" htmlFor="closing_date" error={errors.closing_date?.message}>
                <Input id="closing_date" type="date" {...register('closing_date')} invalid={Boolean(errors.closing_date)} />
              </FormField>
            </div>
            <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
              <MoneyInput id="counted_cash" label="Espèces comptées" value={watch('counted_cash')} onChange={(v) => setValue('counted_cash', v ?? 0, { shouldValidate: true })} error={errors.counted_cash?.message} />
              <MoneyInput id="counted_mobile_money" label="Mobile money compté" value={watch('counted_mobile_money')} onChange={(v) => setValue('counted_mobile_money', v ?? 0, { shouldValidate: true })} error={errors.counted_mobile_money?.message} />
              <MoneyInput id="counted_bank" label="Banque comptée" value={watch('counted_bank')} onChange={(v) => setValue('counted_bank', v ?? 0, { shouldValidate: true })} error={errors.counted_bank?.message} />
              <MoneyInput id="counted_cheque" label="Chèques comptés" value={watch('counted_cheque')} onChange={(v) => setValue('counted_cheque', v ?? 0, { shouldValidate: true })} error={errors.counted_cheque?.message} />
            </div>
            <div className="flex flex-wrap gap-2"><Button type="submit" icon={PlusIcon} loading={creer.isPending}>Enregistrer la clôture</Button></div>
          </form>
        </Card>
      ) : null}

      <Card title="Historique des clôtures">
        {clotures.isLoading ? <Skeleton lignes={5} /> : null}
        {clotures.isError ? <ErrorState message={messageErreur(clotures.error)} onRetry={() => clotures.refetch()} /> : null}
        {!clotures.isLoading && !clotures.isError && items.length === 0 ? (
          <EmptyState title="Aucune clôture" description="Les clôtures de caisse apparaîtront ici." />
        ) : null}
        {!clotures.isLoading && !clotures.isError && items.length > 0 ? (
          <>
            <ResponsiveTable columns={colonnes} rows={items} getKey={(c) => c.id} caption="Clôtures de caisse" />
            <Pagination page={page} pageSize={TAILLE_PAGE} total={clotures.data?.total ?? 0} onPageChange={setPage} />
          </>
        ) : null}
      </Card>
    </div>
  )
}
