import { Link } from 'react-router-dom'
import { Mail, MessageCircle } from 'lucide-react'

const EMAIL = 'phipsipy@gmail.com'
const EMAIL_SUBJECT = 'Demande de démo Sukufe (30 jours)'
const EMAIL_BODY =
  "Bonjour, je souhaite activer une démo de 30 jours de Sukufe pour mon école.\n\nNom de l'école : \nVille : \nTéléphone : \n\nMerci."
const WHATSAPP_MESSAGE = 'Bonjour, je souhaite une démo de 30 jours de Sukufe pour mon école.'
const MAILTO_URL = `mailto:${EMAIL}?subject=${encodeURIComponent(EMAIL_SUBJECT)}&body=${encodeURIComponent(EMAIL_BODY)}`
const WHATSAPP_URL = `https://wa.me/22891038727?text=${encodeURIComponent(WHATSAPP_MESSAGE)}`

const LIEN = 'no-underline transition-colors hover:text-primary'
const TITRE = 'text-sm font-bold text-text'

const DEMO_ROLES = [
  { role: 'director', label: 'Directeur' },
  { role: 'accountant', label: 'Comptable' },
  { role: 'secretary', label: 'Secrétaire' },
  { role: 'teacher', label: 'Enseignant' },
  { role: 'parent', label: 'Parent' },
  { role: 'student', label: 'Élève' },
]

const PAGES_LEGALES = [
  { to: '/mentions-legales', label: 'Mentions légales' },
  { to: '/confidentialite', label: 'Confidentialité' },
  { to: '/cgu', label: "Conditions générales d'utilisation" },
  { to: '/cookies', label: 'Cookies' },
]

function Colonne({ titre, children }) {
  return (
    <div>
      <p className={TITRE}>{titre}</p>
      <ul className="mt-3 space-y-2 text-sm text-text-muted">{children}</ul>
    </div>
  )
}

/** Pied de page public commun : tous les liens utiles, sans soulignement. */
export function SiteFooter() {
  return (
    <footer className="border-t border-border bg-surface">
      <div className="mx-auto grid max-w-6xl gap-8 px-4 py-10 sm:px-6 md:grid-cols-2 lg:grid-cols-4">
        <div>
          <Link to="/" className="inline-block no-underline" aria-label="Accueil Sukufe">
            <img src="/logo.png" alt="Sukufe" className="h-14 w-auto max-w-[180px] object-contain" />
          </Link>
          <p className="mt-3 max-w-xs text-sm text-text-muted">
            La gestion scolaire claire, du cahier au reçu.
          </p>
          <ul className="mt-4 space-y-2 text-sm text-text-muted">
            <li>
              <a className={`inline-flex items-center gap-2 ${LIEN}`} href={MAILTO_URL}>
                <Mail size={15} aria-hidden="true" /> {EMAIL}
              </a>
            </li>
            <li>
              <a
                className={`inline-flex items-center gap-2 ${LIEN}`}
                href={WHATSAPP_URL}
                target="_blank"
                rel="noreferrer"
              >
                <MessageCircle size={15} aria-hidden="true" /> WhatsApp : +228 91 03 87 27
              </a>
            </li>
          </ul>
        </div>

        <Colonne titre="Découvrir">
          <li><Link className={LIEN} to="/">Accueil</Link></li>
          <li><Link className={LIEN} to="/demo">Démo en un clic</Link></li>
          <li><Link className={LIEN} to="/inscription-demo">Créer un espace démo (30 jours)</Link></li>
          <li><Link className={LIEN} to="/connexion">Connexion</Link></li>
          <li><Link className={LIEN} to="/reinitialisation">Réinitialiser le mot de passe</Link></li>
        </Colonne>

        <Colonne titre="Espaces démo par rôle">
          {DEMO_ROLES.map(({ role, label }) => (
            <li key={role}>
              <Link className={LIEN} to={`/demo?role=${role}`}>
                {label}
              </Link>
            </li>
          ))}
        </Colonne>

        <Colonne titre="Informations légales">
          {PAGES_LEGALES.map(({ to, label }) => (
            <li key={to}>
              <Link className={LIEN} to={to}>{label}</Link>
            </li>
          ))}
        </Colonne>
      </div>

      <div className="border-t border-border px-4 py-4 text-center text-xs text-text-muted sm:px-6">
        © {new Date().getFullYear()} Sukufe. Tous droits réservés.
      </div>
    </footer>
  )
}
