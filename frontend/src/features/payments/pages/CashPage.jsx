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
import { CheckIcon, PlusIcon } from '../../../components/ui/icons.js'
import { messageErreur } from '../../../lib/api/erreur.js'
import { formatDateFr, formatFcfa } from '../../../lib/format.js'
import { peut } from '../../../lib/permissions.js'
import { useAuth } from '../../../app/auth-context.js'
import { useToast } from '../../../app/toast-context.js'
import { useApprouverCloture, useClotures, useCreerCloture } from '../hooks.js'
import { schemaCloture } from '../schemas.js'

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

/**
 * @param {{montants: object | undefined}} props
 */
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
  const [approbationId, setApprobationId] = useState(null)

  const clotures = useClotures({ page, page_size: TAILLE_PAGE })
  const creer = useCreerCloture()
  const approuver = useApprouverCloture()

  const {
    register,
    handleSubmit,
    watch,
    setValue,
    reset,
    formState: { errors },
  } = useForm({
    resolver: zodResolver(schemaCloture),
    defaultValues: {
      closing_date: aujourdhuiIso(),
      counted_cash: 0,
      counted_mobile_money: 0,
      counted_bank: 0,
      counted_cheque: 0,
    },
  })

  const soumettre = handleSubmit(async (valeurs) => {
    try {
      await creer.mutateAsync(valeurs)
      notify('success', 'La clôture de caisse a été enregistrée.')
      reset({
        closing_date: aujourdhuiIso(),
        counted_cash: 0,
        counted_mobile_money: 0,
        counted_bank: 0,
        counted_cheque: 0,
      })
    } catch (err) {
      notify('error', messageErreur(err, "Impossible d'enregistrer la clôture."))
    }
  })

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
    {
      key: 'expected',
      header: 'Attendu',
      render: (c) => <MontantsParMoyen montants={c.expected_amounts} />,
    },
    {
      key: 'counted',
      header: 'Compté',
      render: (c) => <MontantsParMoyen montants={c.counted_amounts} />,
    },
    {
      key: 'difference',
      header: 'Écart',
      render: (c) => <MontantsParMoyen montants={c.difference_amounts} />,
    },
    {
      key: 'actions',
      header: 'Actions',
      align: 'right',
      render: (c) =>
        estDirecteur && c.status === 'open' ? (
          <Button
            size="sm"
            variant="secondary"
            icon={CheckIcon}
            onClick={() => confirmerApprobation(c.id)}
            loading={approbationId === c.id}
          >
            Approuver
          </Button>
        ) : (
          <span className="text-sm text-text-muted">—</span>
        ),
    },
  ]

  const items = clotures.data?.items || []

  return (
    <div className="flex flex-col gap-6">
      <PageHeader
        title="Caisse"
        subtitle="Enregistrez les clôtures journalières et suivez les écarts par moyen de paiement."
      />

      {peutGererCaisse ? (
        <Card title="Nouvelle clôture">
          <form className="flex flex-col gap-4" onSubmit={soumettre} noValidate>
            <div className="max-w-xs">
              <FormField label="Date de clôture" htmlFor="closing_date" error={errors.closing_date?.message}>
                <Input id="closing_date" type="date" {...register('closing_date')} invalid={Boolean(errors.closing_date)} />
              </FormField>
            </div>

            <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
              <MoneyInput
                id="counted_cash"
                label="Espèces comptées"
                value={watch('counted_cash')}
                onChange={(v) => setValue('counted_cash', v ?? 0, { shouldValidate: true })}
                error={errors.counted_cash?.message}
              />
              <MoneyInput
                id="counted_mobile_money"
                label="Mobile money compté"
                value={watch('counted_mobile_money')}
                onChange={(v) => setValue('counted_mobile_money', v ?? 0, { shouldValidate: true })}
                error={errors.counted_mobile_money?.message}
              />
              <MoneyInput
                id="counted_bank"
                label="Banque comptée"
                value={watch('counted_bank')}
                onChange={(v) => setValue('counted_bank', v ?? 0, { shouldValidate: true })}
                error={errors.counted_bank?.message}
              />
              <MoneyInput
                id="counted_cheque"
                label="Chèques comptés"
                value={watch('counted_cheque')}
                onChange={(v) => setValue('counted_cheque', v ?? 0, { shouldValidate: true })}
                error={errors.counted_cheque?.message}
              />
            </div>

            <div className="flex flex-wrap gap-2">
              <Button type="submit" icon={PlusIcon} loading={creer.isPending}>
                Enregistrer la clôture
              </Button>
            </div>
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
            <ResponsiveTable
              columns={colonnes}
              rows={items}
              getKey={(c) => c.id}
              caption="Clôtures de caisse"
              renderCard={(c) => (
                <div className="flex flex-col gap-3">
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <p className="text-base font-semibold text-text">{formatDateFr(c.closing_date)}</p>
                      <p className="text-sm text-text-muted">Clôture du {formatDateFr(c.closing_date)}</p>
                    </div>
                    <StatusBadge status={c.status} />
                  </div>

                  <div className="grid gap-3 sm:grid-cols-3">
                    <div>
                      <p className="mb-1 text-xs font-bold uppercase tracking-wide text-text-muted">Attendu</p>
                      <MontantsParMoyen montants={c.expected_amounts} />
                    </div>
                    <div>
                      <p className="mb-1 text-xs font-bold uppercase tracking-wide text-text-muted">Compté</p>
                      <MontantsParMoyen montants={c.counted_amounts} />
                    </div>
                    <div>
                      <p className="mb-1 text-xs font-bold uppercase tracking-wide text-text-muted">Écart</p>
                      <MontantsParMoyen montants={c.difference_amounts} />
                    </div>
                  </div>

                  {estDirecteur && c.status === 'open' ? (
                    <div>
                      <Button
                        size="sm"
                        variant="secondary"
                        icon={CheckIcon}
                        onClick={() => confirmerApprobation(c.id)}
                        loading={approbationId === c.id}
                      >
                        Approuver
                      </Button>
                    </div>
                  ) : null}
                </div>
              )}
            />
            <Pagination page={page} pageSize={TAILLE_PAGE} total={clotures.data?.total || 0} onChange={setPage} />
          </>
        ) : null}
      </Card>
    </div>
  )
}
