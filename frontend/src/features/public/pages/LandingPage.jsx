import { Link, Navigate } from 'react-router-dom'
import { ArrowRight, BadgeCheck, Clock3, Mail, MessageCircle, ShieldCheck, Wallet } from 'lucide-react'
import { useAuth } from '../../../app/auth-context.js'
import { Button } from '../../../components/ui/Button.jsx'
import { Card } from '../../../components/ui/Card.jsx'

const EMAIL = 'phipsipy@gmail.com'
const EMAIL_SUBJECT = 'Demande de démo Sukufe (30 jours)'
const EMAIL_BODY =
  "Bonjour, je souhaite activer une démo de 30 jours de Sukufe pour mon école.\n\nNom de l'école : \nVille : \nTéléphone : \n\nMerci."
const WHATSAPP_MESSAGE =
  'Bonjour, je souhaite une démo de 30 jours de Sukufe pour mon école.'
const WHATSAPP_URL = `https://wa.me/22891038727?text=${encodeURIComponent(WHATSAPP_MESSAGE)}`
const MAILTO_URL = `mailto:${EMAIL}?subject=${encodeURIComponent(EMAIL_SUBJECT)}&body=${encodeURIComponent(EMAIL_BODY)}`

const points = [
  {
    titre: 'Encaissements clairs',
    texte: 'Suivez les paiements, les reçus et les soldes sans calcul manuel.',
    icon: Wallet,
  },
  {
    titre: 'Contrôle par rôle',
    texte: 'Directeur, comptable, secrétaire, enseignant, parent : chacun voit ce qui le concerne.',
    icon: ShieldCheck,
  },
  {
    titre: 'Essai 30 jours',
    texte: "Créez votre espace de démonstration et testez avec l'année scolaire 2026-2027.",
    icon: Clock3,
  },
]

const etapes = [
  'Créez votre espace démo en quelques minutes.',
  'Ajoutez vos classes, élèves et frais.',
  'Encaissez, relancez et suivez les impayés.',
]

export function LandingPage() {
  const { utilisateur, statut } = useAuth()
  if (statut === 'loading') return null
  if (utilisateur) return <Navigate to="/tableau-de-bord" replace />

  return (
    <div className="min-h-screen bg-bg text-text">
      <header className="border-b border-border bg-surface/90 backdrop-blur">
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-4 py-4 sm:px-6">
          <Link to="/" className="flex items-center gap-3">
            <img src="/logo.png" alt="Sukufe" className="h-11 w-11 rounded-box object-cover" />
            <div>
              <p className="text-lg font-bold text-primary">Sukufe</p>
              <p className="hidden text-xs text-text-muted sm:block">Gestion scolaire</p>
            </div>
          </Link>
          <div className="flex items-center gap-2">
            <Link to="/connexion">
              <Button variant="secondary">Se connecter</Button>
            </Link>
            <Link to="/inscription-demo" className="hidden sm:block">
              <Button icon={ArrowRight}>Créer mon espace démo</Button>
            </Link>
          </div>
        </div>
      </header>

      <main>
        <section className="mx-auto grid max-w-6xl gap-10 px-4 py-14 sm:px-6 lg:grid-cols-2 lg:items-center lg:py-20">
          <div>
            <p className="inline-flex items-center gap-2 rounded-full bg-primary-soft px-3 py-1 text-sm font-semibold text-primary">
              <BadgeCheck size={16} aria-hidden="true" />
              Essai gratuit de 30 jours
            </p>
            <h1 className="mt-5 text-4xl font-bold leading-tight text-text sm:text-5xl">
              La gestion scolaire claire, du cahier au reçu.
            </h1>
            <p className="mt-5 max-w-xl text-lg text-text-muted">
              Sukufe aide les écoles à suivre les élèves, les frais, les encaissements et les
              relances dans un espace simple, sécurisé et adapté au terrain.
            </p>
            <div className="mt-8 flex flex-col gap-3 sm:flex-row">
              <Link to="/inscription-demo">
                <Button icon={ArrowRight} className="w-full sm:w-auto">Créer mon espace démo</Button>
              </Link>
              <a href={WHATSAPP_URL} target="_blank" rel="noreferrer">
                <Button variant="secondary" icon={MessageCircle} className="w-full sm:w-auto">
                  Discuter sur WhatsApp
                </Button>
              </a>
            </div>
            <p className="mt-4 text-sm text-text-muted">
              Démo 30 jours. Après l’essai, le compte passe en lecture seule jusqu’à réactivation.
            </p>
          </div>

          <Card className="overflow-hidden border-primary/20">
            <img src="/logo.png" alt="Logo Sukufe" className="mx-auto max-h-72 w-full object-contain" />
            <div className="mt-4 grid gap-3 sm:grid-cols-3">
              {etapes.map((etape, index) => (
                <div key={etape} className="rounded-field bg-bg p-3">
                  <p className="text-xs font-bold text-primary">Étape {index + 1}</p>
                  <p className="mt-1 text-sm text-text-muted">{etape}</p>
                </div>
              ))}
            </div>
          </Card>
        </section>

        <section className="border-y border-border bg-surface">
          <div className="mx-auto grid max-w-6xl gap-4 px-4 py-12 sm:px-6 md:grid-cols-3">
            {points.map((point) => {
              const Icon = point.icon
              return (
                <Card key={point.titre}>
                  <div className="flex items-start gap-3">
                    <div className="rounded-box bg-primary-soft p-2 text-primary">
                      <Icon size={20} aria-hidden="true" />
                    </div>
                    <div>
                      <h2 className="text-base font-bold text-text">{point.titre}</h2>
                      <p className="mt-1 text-sm text-text-muted">{point.texte}</p>
                    </div>
                  </div>
                </Card>
              )
            })}
          </div>
        </section>

        <section className="mx-auto max-w-6xl px-4 py-14 sm:px-6">
          <div className="rounded-box border border-border bg-surface p-6 sm:p-8">
            <div className="max-w-2xl">
              <h2 className="text-2xl font-bold text-text">Prêt à essayer Sukufe ?</h2>
              <p className="mt-2 text-base text-text-muted">
                Créez votre espace démo ou contactez-nous directement. Nous vous aidons à démarrer.
              </p>
            </div>
            <div className="mt-6 flex flex-col gap-3 sm:flex-row">
              <Link to="/inscription-demo">
                <Button icon={ArrowRight} className="w-full sm:w-auto">Créer mon espace démo</Button>
              </Link>
              <a href={MAILTO_URL}>
                <Button variant="secondary" icon={Mail} className="w-full sm:w-auto">
                  Écrire par e-mail
                </Button>
              </a>
              <a href={WHATSAPP_URL} target="_blank" rel="noreferrer">
                <Button variant="secondary" icon={MessageCircle} className="w-full sm:w-auto">
                  WhatsApp
                </Button>
              </a>
            </div>
          </div>
        </section>
      </main>

      <footer className="border-t border-border bg-surface">
        <div className="mx-auto grid max-w-6xl gap-8 px-4 py-10 sm:px-6 md:grid-cols-3">
          <div>
            <div className="flex items-center gap-3">
              <img src="/logo.png" alt="Sukufe" className="h-10 w-10 rounded-box object-cover" />
              <div>
                <p className="text-base font-bold text-primary">Sukufe</p>
                <p className="text-sm text-text-muted">La gestion scolaire claire, du cahier au reçu.</p>
              </div>
            </div>
          </div>
          <div>
            <p className="text-sm font-bold text-text">Contact</p>
            <ul className="mt-3 space-y-2 text-sm text-text-muted">
              <li>
                <a className="underline hover:text-primary" href={MAILTO_URL}>
                  {EMAIL}
                </a>
              </li>
              <li>
                <a className="underline hover:text-primary" href={WHATSAPP_URL} target="_blank" rel="noreferrer">
                  WhatsApp : +228 91 03 87 27
                </a>
              </li>
            </ul>
          </div>
          <div>
            <p className="text-sm font-bold text-text">Accès</p>
            <ul className="mt-3 space-y-2 text-sm text-text-muted">
              <li><Link className="underline hover:text-primary" to="/connexion">Connexion</Link></li>
              <li><Link className="underline hover:text-primary" to="/inscription-demo">Créer un espace démo</Link></li>
            </ul>
          </div>
        </div>
        <div className="border-t border-border px-4 py-4 text-center text-xs text-text-muted sm:px-6">
          © {new Date().getFullYear()} Sukufe. Tous droits réservés.
        </div>
      </footer>
    </div>
  )
}
