import { useEffect, useRef, useState } from 'react'
import { Link, Navigate, useNavigate, useSearchParams } from 'react-router-dom'
import { useAuth } from '../../../app/auth-context.js'
import { SiteFooter } from '../../../components/layout/SiteFooter.jsx'
import { Button } from '../../../components/ui/Button.jsx'
import { Card } from '../../../components/ui/Card.jsx'
import { messageErreur } from '../../../lib/api/erreur.js'

const ROLES = [
  { value: 'director', label: 'Directeur', desc: 'Vue complète : tableau de bord, élèves, paiements, rapports.' },
  { value: 'accountant', label: 'Comptable', desc: 'Encaissements, reçus, caisse et impayés.' },
  { value: 'secretary', label: 'Secrétaire', desc: 'Élèves, inscriptions et consultation.' },
  { value: 'teacher', label: 'Enseignant', desc: 'Accès aux informations de classe (selon permissions).' },
  { value: 'parent', label: 'Parent', desc: 'Consultation de la situation de vos enfants.' },
  { value: 'student', label: 'Élève', desc: 'Consultation de votre dossier scolaire.' },
]

export function DemoInstantPage() {
  const { utilisateur, statut, connecterDemoInstantanee } = useAuth()
  const navigate = useNavigate()
  const [params, setParams] = useSearchParams()
  const roleParam = params.get('role')
  const role = ROLES.some((r) => r.value === roleParam) ? roleParam : null
  const lance = useRef(false)
  const [erreur, setErreur] = useState('')
  const [chargementRole, setChargementRole] = useState(null)

  useEffect(() => {
    if (!role || statut === 'loading' || utilisateur || lance.current) return
    lance.current = true
    const ouvrir = async () => {
      try {
        await connecterDemoInstantanee(role)
        navigate('/tableau-de-bord', { replace: true })
      } catch (e) {
        setErreur(messageErreur(e, "Impossible d'ouvrir la démo pour le moment."))
        lance.current = false
      }
    }
    ouvrir()
  }, [statut, utilisateur, connecterDemoInstantanee, navigate, role])

  const choisir = async (value) => {
    setErreur('')
    setChargementRole(value)
    setParams({ role: value })
  }

  if (statut === 'loading') return null
  if (utilisateur) return <Navigate to="/tableau-de-bord" replace />

  return (
    <div className="flex min-h-screen flex-col bg-bg">
      <main className="flex-1 px-4 py-10">
        <div className="mx-auto max-w-2xl">
          <Card>
            <div className="flex flex-col items-center gap-4 text-center">
              <img src="/logo.png" alt="Sukufe" className="h-14 w-auto object-contain" />
              <h1 className="text-2xl font-bold text-text">Découvrir la démo</h1>
              <p className="text-sm text-text-muted max-w-lg">
                Choisissez un profil pour ouvrir l&apos;espace démo pré-rempli (données fictives). Les données sont réinitialisées toutes les 3 heures.
              </p>
            </div>

            {!role ? (
              <div className="mt-6 grid gap-3 sm:grid-cols-2">
                {ROLES.map((r) => (
                  <button
                    key={r.value}
                    type="button"
                    onClick={() => choisir(r.value)}
                    disabled={Boolean(chargementRole)}
                    className="rounded-box border border-border bg-surface p-4 text-left transition hover:border-primary/40 hover:bg-primary-soft/30 disabled:opacity-60"
                  >
                    <p className="font-semibold text-text">{r.label}</p>
                    <p className="mt-1 text-sm text-text-muted">{r.desc}</p>
                  </button>
                ))}
              </div>
            ) : (
              <div className="mt-6 flex flex-col items-center gap-4 text-center">
                {!erreur ? (
                  <>
                    <p className="text-sm text-text-muted">Préparation du compte {ROLES.find((r) => r.value === role)?.label}…</p>
                    <div className="h-10 w-10 animate-spin rounded-full border-4 border-primary-soft border-t-primary" aria-label="Chargement" />
                  </>
                ) : (
                  <>
                    <p className="text-sm text-danger" role="alert">{erreur}</p>
                    <div className="flex gap-3">
                      <Button onClick={() => { setErreur(''); lance.current = false; setParams({ role }) }}>Réessayer</Button>
                      <Button variant="secondary" onClick={() => { setErreur(''); lance.current = false; setParams({}) }}>Changer de profil</Button>
                    </div>
                  </>
                )}
              </div>
            )}

            <div className="mt-6 text-center">
              <Link to="/" className="text-sm font-medium text-primary underline">Retour à l&apos;accueil</Link>
            </div>
          </Card>
        </div>
      </main>
      <SiteFooter />
    </div>
  )
}
