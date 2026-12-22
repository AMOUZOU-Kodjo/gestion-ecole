import { useQuery } from '@tanstack/react-query'
import { Card } from '../../../components/ui/Card.jsx'
import { ErrorState } from '../../../components/ui/ErrorState.jsx'
import { PageHeader } from '../../../components/ui/PageHeader.jsx'
import { Skeleton } from '../../../components/ui/Skeleton.jsx'
import { lireEspaceEnseignant } from '../api.js'

const JOURS = ['Lundi', 'Mardi', 'Mercredi', 'Jeudi', 'Vendredi', 'Samedi', 'Dimanche']

export function TeacherSpacePage() {
  const espace = useQuery({ queryKey: ['teacher-me'], queryFn: lireEspaceEnseignant })

  if (espace.isLoading) return <Skeleton lignes={6} />
  if (espace.isError) return <ErrorState message="Impossible de charger votre espace." onRetry={espace.refetch} />

  const donnees = espace.data || {}
  const p = donnees.profile || {}
  const paiements = donnees.payments || []
  const emploi = donnees.timetable || []

  return (
    <div className="space-y-6">
      <PageHeader title="Mon espace enseignant" subtitle="Profil, emploi du temps et paiements." />

      <Card title="Mon profil / état du personnel (lecture seule)">
        <dl className="grid gap-3 text-sm sm:grid-cols-2">
          <div>
            <dt className="font-medium text-text-muted">Niveau d’étude</dt>
            <dd className="text-text">{p.education_level || '—'}</dd>
          </div>
          <div>
            <dt className="font-medium text-text-muted">Diplômes</dt>
            <dd className="text-text">{p.diplomas || '—'}</dd>
          </div>
        </dl>
      </Card>

      <Card title="Mon emploi du temps">
        {emploi.length === 0 ? <p className="text-sm text-text-muted">Aucun créneau planifié.</p> : (
          <ul className="divide-y divide-border text-sm">
            {emploi.map((c) => (
              <li key={c.id} className="flex flex-wrap items-center justify-between gap-2 py-2">
                <span className="font-medium">{JOURS[c.weekday] || c.weekday} · {c.start_time}–{c.end_time}</span>
                <span className="text-text-muted">{[c.subject, c.classroom, c.room].filter(Boolean).join(' · ')}</span>
              </li>
            ))}
          </ul>
        )}
      </Card>

      <Card title="Paiements et virements (lecture seule)">
        {paiements.length === 0 ? <p className="text-sm text-text-muted">Aucun paiement enregistré.</p> : (
          <div className="overflow-auto">
            <table className="min-w-full text-sm">
              <thead><tr className="text-left text-text-muted"><th className="py-2 pr-3">Date</th><th className="py-2 pr-3">Montant</th><th className="py-2 pr-3">Type</th><th className="py-2 pr-3">Référence</th><th className="py-2">Note</th></tr></thead>
              <tbody>
                {paiements.map((m) => (
                  <tr key={m.id} className="border-t border-border">
                    <td className="py-2 pr-3">{new Date(m.paid_at).toLocaleDateString('fr-FR')}</td>
                    <td className="py-2 pr-3">{Number(m.amount).toLocaleString('fr-FR')} FCFA</td>
                    <td className="py-2 pr-3">{m.kind}</td>
                    <td className="py-2 pr-3">{m.reference || '—'}</td>
                    <td className="py-2">{m.note || '—'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  )
}
