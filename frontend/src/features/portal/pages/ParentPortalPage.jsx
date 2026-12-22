import { useQuery } from '@tanstack/react-query'
import { useAuth } from '../../../app/auth-context.js'
import { Card } from '../../../components/ui/Card.jsx'
import { EmptyState } from '../../../components/ui/EmptyState.jsx'
import { ErrorState } from '../../../components/ui/ErrorState.jsx'
import { PageHeader } from '../../../components/ui/PageHeader.jsx'
import { Skeleton } from '../../../components/ui/Skeleton.jsx'
import { lirePortailParent } from '../api.js'
import { telecharger } from '../../../lib/api/client.js'
import { Button } from '../../../components/ui/Button.jsx'

export function ParentPortalPage() {
  const { utilisateur } = useAuth()
  const eleve = utilisateur?.role === 'student'
  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ['portal-me'],
    queryFn: lirePortailParent,
  })

  if (isLoading) return <Skeleton className="h-40" />
  if (error) return <ErrorState message="Impossible de charger le portail parent." onRetry={refetch} />

  const students = data?.students || []
  const payments = data?.payments || []
  const grades = data?.grades || []
  const attendances = data?.attendances || []
  const messages = data?.messages || []

  return (
    <div className="space-y-6">
      <PageHeader
        title={eleve ? 'Mon espace élève' : 'Espace parent'}
        subtitle={eleve ? 'Consultez votre dossier scolaire.' : 'Consultez la situation scolaire de vos enfants.'}
      />

      <Card title={eleve ? 'Mon dossier' : 'Mes enfants'}>
        {students.length === 0 ? <EmptyState title="Aucun élève lié" description="Aucun élève n'est lié à ce compte pour le moment." /> : (
          <ul className="divide-y divide-border">
            {students.map((s) => (
              <li key={s.id} className="py-3 text-sm">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <span className="font-medium">{s.last_name} {s.first_name}</span>
                    <span className="ml-2 text-text-muted">({s.matricule})</span>
                  </div>
                  <div className="text-xs text-text-muted">
                    Dû: {Number(s.total_due || 0).toLocaleString('fr-FR')} · Payé: {Number(s.total_paid || 0).toLocaleString('fr-FR')} · Solde: <span className="font-semibold text-text">{Number(s.balance || 0).toLocaleString('fr-FR')} FCFA</span>
                  </div>
                </div>
              </li>
            ))}
          </ul>
        )}
      </Card>

      <Card title="Paiements et reçus">
        {payments.length === 0 ? <p className="text-sm text-text-muted">Aucun paiement.</p> : (
          <div className="overflow-auto">
            <table className="min-w-full text-sm">
              <thead><tr className="text-left text-text-muted"><th className="py-2 pr-3">Date</th><th className="py-2 pr-3">Montant</th><th className="py-2 pr-3">Statut</th><th className="py-2">Reçu</th></tr></thead>
              <tbody>
                {payments.map((p) => (
                  <tr key={p.id} className="border-t border-border">
                    <td className="py-2 pr-3">{new Date(p.paid_at).toLocaleDateString('fr-FR')}</td>
                    <td className="py-2 pr-3">{Number(p.amount).toLocaleString('fr-FR')} FCFA</td>
                    <td className="py-2 pr-3">{p.status}</td>
                    <td className="py-2">{p.receipt?.id ? <Button variant="ghost" size="sm" onClick={() => telecharger(`/portal/receipts/${p.receipt.id}/pdf`, {}, `recu-${p.receipt.number || p.receipt.id}.pdf`)}>Télécharger</Button> : '-'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      <Card title="Notes et bulletins">
        {grades.length === 0 ? <p className="text-sm text-text-muted">Aucune note.</p> : (
          <ul className="space-y-1 text-sm">
            {grades.map((g) => <li key={g.id}>{g.subject_name ? `${g.subject_name} : ` : ''}{g.value}/20 {g.appreciation ? `— ${g.appreciation}` : ''}</li>)}
          </ul>
        )}
        {(data?.report_cards || []).length > 0 ? (
          <div className="mt-4 border-t border-border pt-3">
            <p className="mb-2 text-sm font-medium text-text">Bulletins</p>
            <div className="flex flex-wrap gap-2">
              {data.report_cards.map((b) => (
                <Button key={`${b.student_id}-${b.term_id}`} variant="secondary" size="sm" onClick={() => telecharger(`/portal/students/${b.student_id}/report-card.pdf?term_id=${b.term_id}`, {}, `bulletin-${b.term_label}.pdf`)}>
                  Télécharger {b.term_label}
                </Button>
              ))}
            </div>
          </div>
        ) : null}
      </Card>

      <Card title="Présences">
        {attendances.length === 0 ? <p className="text-sm text-text-muted">Aucune présence enregistrée.</p> : (
          <ul className="space-y-1 text-sm">
            {attendances.map((a) => <li key={a.id}>{a.date} — {a.status}{a.note ? ` (${a.note})` : ''}</li>)}
          </ul>
        )}
      </Card>

      <Card title="Messages">
        {messages.length === 0 ? <p className="text-sm text-text-muted">Aucun message.</p> : (
          <ul className="space-y-2 text-sm">
            {messages.map((m) => (
              <li key={m.id} className="rounded-md border border-border p-3">
                <p className="text-xs text-text-muted">{new Date(m.created_at).toLocaleString('fr-FR')} · {m.channel} · {m.status}</p>
                <p className="mt-1">{m.body}</p>
              </li>
            ))}
          </ul>
        )}
      </Card>
    </div>
  )
}
