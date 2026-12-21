import { useEffect, useRef, useState } from 'react'
import { Link, Navigate, useNavigate } from 'react-router-dom'
import { useAuth } from '../../../app/auth-context.js'
import { Button } from '../../../components/ui/Button.jsx'
import { Card } from '../../../components/ui/Card.jsx'
import { messageErreur } from '../../../lib/api/erreur.js'

export function DemoInstantPage() {
  const { utilisateur, statut, connecterDemoInstantanee } = useAuth()
  const navigate = useNavigate()
  const lance = useRef(false)
  const [erreur, setErreur] = useState('')

  useEffect(() => {
    if (statut === 'loading' || utilisateur || lance.current) return
    lance.current = true
    const ouvrir = async () => {
      try {
        await connecterDemoInstantanee()
        navigate('/tableau-de-bord', { replace: true })
      } catch (e) {
        setErreur(messageErreur(e, "Impossible d'ouvrir la démo pour le moment."))
      }
    }
    ouvrir()
  }, [statut, utilisateur, connecterDemoInstantanee, navigate])

  if (statut === 'loading') return null
  if (utilisateur) return <Navigate to="/tableau-de-bord" replace />

  return (
    <div className="min-h-screen bg-bg px-4 py-10">
      <div className="mx-auto max-w-lg">
        <Card>
          <div className="flex flex-col items-center gap-4 text-center">
            <img src="/logo.png" alt="Sukufe" className="h-14 w-auto object-contain" />
            <h1 className="text-2xl font-bold text-text">Ouverture de la démo…</h1>
            {!erreur ? (
              <>
                <p className="text-sm text-text-muted">
                  Nous préparons votre espace de démonstration. Cela prend quelques secondes.
                </p>
                <div className="h-10 w-10 animate-spin rounded-full border-4 border-primary-soft border-t-primary" aria-label="Chargement" />
              </>
            ) : (
              <>
                <p className="text-sm text-danger" role="alert">{erreur}</p>
                <div className="flex gap-3">
                  <Button onClick={() => { setErreur(''); lance.current = false; window.location.reload() }}>
                    Réessayer
                  </Button>
                  <Link to="/"><Button variant="secondary">Retour</Button></Link>
                </div>
              </>
            )}
          </div>
        </Card>
      </div>
    </div>
  )
}
