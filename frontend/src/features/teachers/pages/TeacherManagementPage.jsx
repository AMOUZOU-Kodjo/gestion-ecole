import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useAuth } from '../../../app/auth-context.js'
import { useToast } from '../../../app/toast-context.js'
import { Button } from '../../../components/ui/Button.jsx'
import { Card } from '../../../components/ui/Card.jsx'
import { ErrorState } from '../../../components/ui/ErrorState.jsx'
import { Input } from '../../../components/ui/Input.jsx'
import { PageHeader } from '../../../components/ui/PageHeader.jsx'
import { Select } from '../../../components/ui/Select.jsx'
import { Skeleton } from '../../../components/ui/Skeleton.jsx'
import { api } from '../../../lib/api/client.js'
import { messageErreur } from '../../../lib/api/erreur.js'
import {
  ajouterCreneau,
  ajouterPaiementEnseignant,
  enregistrerProfilEnseignantAdmin,
  lireProfilEnseignant,
  listerEnseignants,
} from '../api.js'

const JOURS = ['Lundi', 'Mardi', 'Mercredi', 'Jeudi', 'Vendredi', 'Samedi', 'Dimanche']
const TYPES_PAIEMENT = [
  { value: 'salary', label: 'Salaire' },
  { value: 'transfer', label: 'Virement' },
  { value: 'received', label: 'Paiement reçu' },
  { value: 'other', label: 'Autre' },
]

export function TeacherManagementPage() {
  const { utilisateur } = useAuth()
  const { notify } = useToast()
  const queryClient = useQueryClient()
  const [selectionne, setSelectionne] = useState('')
  const [profil, setProfil] = useState(null)
  const [paiement, setPaiement] = useState({ amount: '', kind: 'transfer', reference: '', note: '' })
  const [creneau, setCreneau] = useState({
    academic_year_id: '',
    classroom_id: '',
    subject_id: '',
    weekday: '0',
    start_time: '08:00',
    end_time: '09:00',
    room: '',
  })

  const estDirecteur = utilisateur?.role === 'director'

  const enseignants = useQuery({ queryKey: ['teachers'], queryFn: listerEnseignants })
  const dossier = useQuery({
    queryKey: ['teacher-admin', selectionne],
    queryFn: () => lireProfilEnseignant(selectionne),
    enabled: Boolean(selectionne),
  })
  const annees = useQuery({
    queryKey: ['academic-years'],
    queryFn: () => api.get('/academic-years', { params: { page_size: 100 } }),
    enabled: estDirecteur,
  })
  const classes = useQuery({
    queryKey: ['classrooms', creneau.academic_year_id],
    queryFn: () =>
      api.get('/classrooms', {
        params: { academic_year_id: creneau.academic_year_id, page_size: 100 },
      }),
    enabled: estDirecteur && Boolean(creneau.academic_year_id),
  })
  const matieres = useQuery({
    queryKey: ['subjects'],
    queryFn: () => api.get('/subjects', { params: { page_size: 100 } }),
    enabled: estDirecteur,
  })

  const sauvegarderProfil = useMutation({
    mutationFn: () => enregistrerProfilEnseignantAdmin(selectionne, profil || {}),
    onSuccess: () => {
      notify('success', 'Profil enseignant enregistré.')
      queryClient.invalidateQueries({ queryKey: ['teacher-admin', selectionne] })
      queryClient.invalidateQueries({ queryKey: ['teachers'] })
    },
    onError: (erreur) => notify('error', messageErreur(erreur)),
  })

  const enregistrerPaiement = useMutation({
    mutationFn: () =>
      ajouterPaiementEnseignant({
        user_id: selectionne,
        amount: paiement.amount,
        kind: paiement.kind,
        reference: paiement.reference || null,
        note: paiement.note || null,
      }),
    onSuccess: () => {
      notify('success', 'Paiement enregistré.')
      setPaiement({ amount: '', kind: 'transfer', reference: '', note: '' })
      queryClient.invalidateQueries({ queryKey: ['teacher-admin', selectionne] })
    },
    onError: (erreur) => notify('error', messageErreur(erreur)),
  })

  const enregistrerCreneau = useMutation({
    mutationFn: () =>
      ajouterCreneau({
        ...creneau,
        teacher_user_id: selectionne,
        weekday: Number(creneau.weekday),
        subject_id: creneau.subject_id || null,
        room: creneau.room || null,
      }),
    onSuccess: () => notify('success', 'Créneau ajouté à l’emploi du temps.'),
    onError: (erreur) => notify('error', messageErreur(erreur)),
  })

  if (enseignants.isLoading) return <Skeleton lignes={5} />
  if (enseignants.isError)
    return <ErrorState message="Impossible de charger les enseignants." onRetry={enseignants.refetch} />

  const liste = enseignants.data || []
  const actif = liste.find((e) => e.id === selectionne)
  const p = profil || dossier.data?.profile || {}
  const paiements = dossier.data?.payments || []

  return (
    <div className="space-y-6">
      <PageHeader
        title="Espace enseignants / RH"
        subtitle="Saisir le profil, les paiements et l’emploi du temps des enseignants."
      />

      <Card title="Choisir un enseignant">
        {liste.length === 0 ? (
          <p className="text-sm text-text-muted">Aucun compte enseignant dans cette école.</p>
        ) : (
          <Select
            aria-label="Enseignant"
            placeholder="Sélectionner un enseignant…"
            options={liste.map((e) => ({ value: e.id, label: e.full_name }))}
            value={selectionne}
            onChange={(e) => {
              setSelectionne(e.target.value)
              setProfil(null)
            }}
          />
        )}
      </Card>

      {actif ? (
        <>
          <Card title={`Profil de ${actif.full_name}`}>
            <div className="grid gap-3 sm:grid-cols-3">
              <label className="text-sm">
                <span className="mb-1 block font-medium">Niveau d’étude</span>
                <Input
                  value={p.education_level || ''}
                  onChange={(e) => setProfil({ ...p, education_level: e.target.value })}
                  placeholder="Ex. Licence, Master…"
                />
              </label>
              <label className="text-sm sm:col-span-2">
                <span className="mb-1 block font-medium">Diplômes</span>
                <Input
                  value={p.diplomas || ''}
                  onChange={(e) => setProfil({ ...p, diplomas: e.target.value })}
                  placeholder="Ex. CAPES, BEPC…"
                />
              </label>
            </div>
            <div className="mt-3 flex justify-end">
              <Button loading={sauvegarderProfil.isPending} onClick={() => sauvegarderProfil.mutate()}>
                Enregistrer le profil
              </Button>
            </div>
          </Card>

          <Card title="Virements et paiements reçus">
            <div className="grid gap-3 sm:grid-cols-4">
              <label className="text-sm">
                <span className="mb-1 block font-medium">Montant (FCFA)</span>
                <Input
                  type="number"
                  value={paiement.amount}
                  onChange={(e) => setPaiement({ ...paiement, amount: e.target.value })}
                />
              </label>
              <label className="text-sm">
                <span className="mb-1 block font-medium">Type</span>
                <Select
                  options={TYPES_PAIEMENT}
                  value={paiement.kind}
                  onChange={(e) => setPaiement({ ...paiement, kind: e.target.value })}
                />
              </label>
              <label className="text-sm">
                <span className="mb-1 block font-medium">Référence</span>
                <Input
                  value={paiement.reference}
                  onChange={(e) => setPaiement({ ...paiement, reference: e.target.value })}
                />
              </label>
              <label className="text-sm">
                <span className="mb-1 block font-medium">Note</span>
                <Input
                  value={paiement.note}
                  onChange={(e) => setPaiement({ ...paiement, note: e.target.value })}
                />
              </label>
            </div>
            <div className="mt-3 flex justify-end">
              <Button
                loading={enregistrerPaiement.isPending}
                onClick={() => enregistrerPaiement.mutate()}
              >
                Ajouter le paiement
              </Button>
            </div>
            {paiements.length > 0 ? (
              <div className="mt-4 overflow-auto">
                <table className="min-w-full text-sm">
                  <thead>
                    <tr className="text-left text-text-muted">
                      <th className="py-2 pr-3">Date</th>
                      <th className="py-2 pr-3">Montant</th>
                      <th className="py-2 pr-3">Type</th>
                      <th className="py-2 pr-3">Référence</th>
                      <th className="py-2">Note</th>
                    </tr>
                  </thead>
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
            ) : null}
          </Card>

          {estDirecteur ? (
            <Card title="Emploi du temps (créneau simple)">
              <div className="grid gap-3 sm:grid-cols-3">
                <label className="text-sm">
                  <span className="mb-1 block font-medium">Année</span>
                  <Select
                    placeholder="Choisir…"
                    options={(annees.data?.items || []).map((a) => ({ value: a.id, label: a.label }))}
                    value={creneau.academic_year_id}
                    onChange={(e) =>
                      setCreneau({ ...creneau, academic_year_id: e.target.value, classroom_id: '' })
                    }
                  />
                </label>
                <label className="text-sm">
                  <span className="mb-1 block font-medium">Classe</span>
                  <Select
                    placeholder="Choisir…"
                    options={(classes.data?.items || []).map((c) => ({ value: c.id, label: c.name }))}
                    value={creneau.classroom_id}
                    onChange={(e) => setCreneau({ ...creneau, classroom_id: e.target.value })}
                  />
                </label>
                <label className="text-sm">
                  <span className="mb-1 block font-medium">Matière (optionnel)</span>
                  <Select
                    placeholder="Aucune"
                    options={(matieres.data?.items || []).map((m) => ({ value: m.id, label: m.name }))}
                    value={creneau.subject_id}
                    onChange={(e) => setCreneau({ ...creneau, subject_id: e.target.value })}
                  />
                </label>
                <label className="text-sm">
                  <span className="mb-1 block font-medium">Jour</span>
                  <Select
                    options={JOURS.map((j, i) => ({ value: String(i), label: j }))}
                    value={creneau.weekday}
                    onChange={(e) => setCreneau({ ...creneau, weekday: e.target.value })}
                  />
                </label>
                <label className="text-sm">
                  <span className="mb-1 block font-medium">Début</span>
                  <Input
                    type="time"
                    value={creneau.start_time}
                    onChange={(e) => setCreneau({ ...creneau, start_time: e.target.value })}
                  />
                </label>
                <label className="text-sm">
                  <span className="mb-1 block font-medium">Fin</span>
                  <Input
                    type="time"
                    value={creneau.end_time}
                    onChange={(e) => setCreneau({ ...creneau, end_time: e.target.value })}
                  />
                </label>
              </div>
              <div className="mt-3 flex justify-end">
                <Button
                  loading={enregistrerCreneau.isPending}
                  disabled={!creneau.academic_year_id || !creneau.classroom_id}
                  onClick={() => enregistrerCreneau.mutate()}
                >
                  Ajouter le créneau
                </Button>
              </div>
            </Card>
          ) : null}
        </>
      ) : null}
    </div>
  )
}
