import { useState } from 'react'
import { Card } from '../../../components/ui/Card.jsx'
import { EmptyState } from '../../../components/ui/EmptyState.jsx'
import { ErrorState } from '../../../components/ui/ErrorState.jsx'
import { PageHeader } from '../../../components/ui/PageHeader.jsx'
import { Skeleton } from '../../../components/ui/Skeleton.jsx'
import { StatCard } from '../../../components/ui/StatCard.jsx'
import { DashboardIcon, MoneyIcon, OverdueIcon, ReportsIcon } from '../../../components/ui/icons.js'
import { messageErreur } from '../../../lib/api/erreur.js'
import { formatDateFr, formatFcfa } from '../../../lib/format.js'
import { useDashboardSummary } from '../hooks.js'
import { LargestOverdueTable } from '../components/LargestOverdueTable.jsx'
import { PeriodSelector } from '../components/PeriodSelector.jsx'
import { RateTable } from '../components/RateTable.jsx'

/** @param {number} valeur */
function formatTaux(valeur) {
  return `${new Intl.NumberFormat('fr-FR', { maximumFractionDigits: 2 }).format(valeur)}\u202f%`
}

const LIBELLES_PERIODE = { day: 'du jour', week: 'de la semaine', month: 'du mois' }

/** Tableau de bord du directeur : chiffres renvoyés par l'API, sans calcul local. */
export function DashboardPage() {
  const [period, setPeriod] = useState('month')
  const resume = useDashboardSummary(period)

  const data = resume.data

  return (
    <div className="space-y-6">
      <PageHeader
        title="Tableau de bord"
        subtitle={
          data
            ? `Période ${LIBELLES_PERIODE[period]} · du ${formatDateFr(data.period_start)} au ${formatDateFr(data.period_end)}`
            : "Vue d'ensemble des encaissements et des impayés."
        }
        actions={<PeriodSelector value={period} onChange={setPeriod} />}
      />

      {resume.isLoading ? (
        <div className="space-y-4">
          <Skeleton lignes={2} />
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            {Array.from({ length: 4 }, (_, i) => (
              <Card key={i}><Skeleton lignes={2} /></Card>
            ))}
          </div>
        </div>
      ) : null}

      {resume.isError ? <ErrorState message={messageErreur(resume.error)} onRetry={() => resume.refetch()} /> : null}

      {!resume.isLoading && !resume.isError && !data ? (
        <EmptyState title="Aucune donnée" description="Le tableau de bord n'a pas de données à afficher." icon={DashboardIcon} />
      ) : null}

      {data ? (
        <>
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <StatCard label="Élèves" value={data.students_count ?? 0} hint="Année scolaire en cours" icon={DashboardIcon} />
            <StatCard label="Enseignants" value={data.teachers_count ?? 0} hint="Comptes actifs" icon={DashboardIcon} />
            <StatCard label="Parents" value={data.parents_count ?? 0} hint="Comptes liés" icon={DashboardIcon} />
            <StatCard label="Classes" value={data.classrooms_count ?? 0} hint="Année scolaire en cours" icon={ReportsIcon} />
          </div>

          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <StatCard label="Attendu" value={formatFcfa(data.expected_amount)} hint={`Période ${LIBELLES_PERIODE[period]}`} icon={ReportsIcon} />
            <StatCard label="Encaissé" value={formatFcfa(data.collected_amount)} hint={`Période ${LIBELLES_PERIODE[period]}`} icon={MoneyIcon} />
            <StatCard label="Impayé" value={formatFcfa(data.outstanding_amount)} hint={`Période ${LIBELLES_PERIODE[period]}`} icon={OverdueIcon} />
            <StatCard label="Taux de recouvrement" value={formatTaux(data.recovery_rate)} hint="Tel que calculé par le serveur" icon={DashboardIcon} />
          </div>

          <div className="grid gap-4 sm:grid-cols-3">
            <StatCard label="Encaissé aujourd'hui" value={formatFcfa(data.collected_today)} />
            <StatCard label="Encaissé cette semaine" value={formatFcfa(data.collected_week)} />
            <StatCard label="Encaissé ce mois" value={formatFcfa(data.collected_month)} />
          </div>

          <div className="grid gap-6 xl:grid-cols-2">
            <LargestOverdueTable rows={data.largest_overdue ?? []} />
            <RateTable title="Taux par niveau" rows={data.by_level ?? []} emptyLabel="Aucune donnée par niveau." />
          </div>

          <RateTable title="Taux par classe" rows={data.by_classroom ?? []} emptyLabel="Aucune donnée par classe." />
        </>
      ) : null}
    </div>
  )
}
