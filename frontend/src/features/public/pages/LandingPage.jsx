import { Link, Navigate } from 'react-router-dom'
import { motion } from 'framer-motion'
import {
  ArrowRight,
  BadgeCheck,
  BookOpenCheck,
  Building2,
  FileText,
  Mail,
  MessageCircle,
  ShieldCheck,
  Users,
  Wallet,
} from 'lucide-react'
import { useAuth } from '../../../app/auth-context.js'
import { SiteFooter } from '../../../components/layout/SiteFooter.jsx'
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
    texte: 'Paiements, reçus PDF, solde dû/payé, échéances et impayés calculés côté serveur.',
    icon: Wallet,
  },
  {
    titre: 'Scolarité complète',
    texte: 'Élèves, classes, notes, présences, bulletins PDF, messages et portail parent/élève.',
    icon: BookOpenCheck,
  },
  {
    titre: 'Contrôle par rôle',
    texte: 'Direction, comptable, secrétaire, enseignant, parent, élève : chacun voit uniquement ce qui le concerne.',
    icon: ShieldCheck,
  },
  {
    titre: 'Données protégées',
    texte: 'Chaque école a son espace isolé, avec traçabilité des actions importantes.',
    icon: BadgeCheck,
  },
]

const etapes = [
  {
    numero: '1',
    titre: "Créer l'espace de l'école",
    texte:
      "Le responsable crée l'espace de l'école (essai 30 jours). L'année scolaire est prête et les comptes de base sont générés.",
    icon: Building2,
  },
  {
    numero: '2',
    titre: 'Inscrire élèves et parents',
    texte:
      "On ajoute les élèves (un par un ou import CSV/Excel), on les inscrit en classe, puis on lie un parent. Les comptes élève/parent sont générés automatiquement.",
    icon: Users,
  },
  {
    numero: '3',
    titre: 'Suivre, payer, consulter',
    texte:
      "L'équipe encaisse et suit les impayés ; enseignants saisissent notes/présences. Parents et élèves consultent leur espace et téléchargent reçus/bulletins PDF.",
    icon: FileText,
  },
]

const parcours = [
  {
    role: 'Direction / comptabilité',
    points: [
      'Voir les effectifs : élèves, enseignants, parents, classes.',
      'Encaisser, émettre un reçu PDF, suivre la caisse et les impayés.',
      'Contrôler les taux de recouvrement par classe et par niveau.',
    ],
  },
  {
    role: 'Secrétariat / enseignants',
    points: [
      'Inscrire les élèves et importer un fichier CSV/Excel.',
      'Saisir les notes et les présences, générer les bulletins PDF.',
      'Consulter le profil RH, les paiements reçus et l’emploi du temps (enseignant).',
    ],
  },
  {
    role: 'Parents / élèves',
    points: [
      'Se connecter avec le matricule (élève) ou le téléphone (parent).',
      'Voir Dû / Payé / Solde, reçus, notes, présences et messages.',
      'Télécharger un reçu ou un bulletin PDF depuis son espace.',
    ],
  },
]

const comptes = [
  {
    titre: 'Compte élève (automatique)',
    texte:
      'Créé à l’ajout ou à l’import d’un élève. Identifiant = matricule. Mot de passe initial = NOM + matricule (affiché une seule fois).',
  },
  {
    titre: 'Compte parent (automatique)',
    texte:
      'Créé lors de la liaison parent↔élève. 1 compte par téléphone, réutilisé pour tous les enfants. Identifiant = téléphone.',
  },
  {
    titre: 'Accès sécurisé',
    texte:
      'Chaque personne ne voit que son périmètre. Les identifiants générés sont remis par l’école ; pas de mot de passe inventé côté élève/parent.',
  },
]

const captures = [
  {
    src: '/screenshots/dashboard.svg',
    titre: 'Tableau de bord direction',
    texte: 'Effectifs, encaissé, impayés et taux de recouvrement en un coup d’œil.',
  },
  {
    src: '/screenshots/bulletin.svg',
    titre: 'Bulletin scolaire PDF',
    texte: 'Notes, moyenne, rang et appréciation — aperçu et téléchargement PDF.',
  },
  {
    src: '/screenshots/parent.svg',
    titre: 'Espace parent / élève',
    texte: 'Solde, reçus, notes, présences et messages, accessibles au bon rôle.',
  },
]

const apparition = {
  cache: { opacity: 0, y: 28 },
  visible: (delai = 0) => ({
    opacity: 1,
    y: 0,
    transition: { duration: 0.55, ease: 'easeOut', delay: delai },
  }),
}

function Reveal({ children, className, delai = 0 }) {
  return (
    <motion.div
      className={className}
      variants={apparition}
      initial="cache"
      whileInView="visible"
      viewport={{ once: true, amount: 0.2 }}
      custom={delai}
    >
      {children}
    </motion.div>
  )
}

export function LandingPage() {
  const { utilisateur, statut } = useAuth()
  if (statut === 'loading') return null
  if (utilisateur) return <Navigate to="/tableau-de-bord" replace />

  return (
    <div className="min-h-screen bg-bg text-text">
      <header className="sticky top-0 z-30 border-b border-border/80 bg-surface/95 backdrop-blur">
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-4 py-3 sm:px-6">
          <Link to="/" className="flex items-center gap-3" aria-label="Accueil Sukufe">
            <img
              src="/logo.png"
              alt="Sukufe"
              className="h-12 w-auto max-w-[160px] object-contain sm:h-14"
            />
          </Link>
          <div className="flex items-center gap-2">
            <Link to="/connexion">
              <Button variant="secondary">Se connecter</Button>
            </Link>
            <Link to="/demo" className="hidden sm:block">
              <Button icon={ArrowRight}>Voir la démo</Button>
            </Link>
          </div>
        </div>
      </header>

      <main>
        <section className="overflow-hidden">
          <div className="mx-auto grid max-w-6xl gap-10 px-4 py-14 sm:px-6 lg:grid-cols-2 lg:items-center lg:py-20">
            <motion.div initial="cache" animate="visible" variants={apparition} custom={0}>
              <p className="inline-flex items-center gap-2 rounded-full bg-primary-soft px-3 py-1 text-sm font-semibold text-primary">
                <BadgeCheck size={16} aria-hidden="true" />
                Gestion scolaire pour les écoles au Togo
              </p>
              <h1 className="mt-5 text-4xl font-bold leading-tight text-text sm:text-5xl">
                La gestion scolaire claire, du cahier au reçu.
              </h1>
              <p className="mt-5 max-w-xl text-lg text-text-muted">
                Sukufe réunit élèves, paiements, notes, présences et communication dans un seul
                espace. Chaque rôle a son tableau de bord, avec des données fiables et des reçus/bulletins PDF.
              </p>
              <div className="mt-8 flex flex-col gap-3 sm:flex-row">
                <Link to="/demo">
                  <Button icon={ArrowRight} className="w-full sm:w-auto">Découvrir la démo</Button>
                </Link>
                <Link to="/inscription-demo">
                  <Button variant="secondary" className="w-full sm:w-auto">Créer mon espace démo (30 jours)</Button>
                </Link>
              </div>
              <p className="mt-4 text-sm text-text-muted">
                Démo instantanée avec données fictives réalistes, sans mot de passe à retenir. L’espace d’essai garde vos propres accès.
              </p>
              <div className="mt-3 flex flex-wrap gap-4 text-sm">
                <a href={WHATSAPP_URL} target="_blank" rel="noreferrer" className="inline-flex items-center gap-2 font-semibold text-primary no-underline hover:text-primary/80">
                  <MessageCircle size={16} aria-hidden="true" /> WhatsApp
                </a>
                <a href={MAILTO_URL} className="inline-flex items-center gap-2 font-semibold text-primary no-underline hover:text-primary/80">
                  <Mail size={16} aria-hidden="true" /> {EMAIL}
                </a>
              </div>
            </motion.div>

            <motion.div
              className="relative"
              initial={{ opacity: 0, y: 24, scale: 0.98 }}
              animate={{ opacity: 1, y: 0, scale: 1 }}
              transition={{ duration: 0.7, ease: 'easeOut', delay: 0.15 }}
            >
              <div className="absolute -inset-4 -z-10 rounded-[2rem] bg-primary-soft/70 blur-2xl" aria-hidden="true" />
              <div className="overflow-hidden rounded-card border border-border bg-surface shadow-[0_20px_60px_rgba(21,128,106,0.14)]">
                <img src="/screenshots/dashboard.svg" alt="Aperçu du tableau de bord Sukufe : effectifs, encaissements et impayés" className="w-full" />
              </div>
              <p className="mt-3 text-center text-xs text-text-muted">Aperçu du tableau de bord (données de démonstration).</p>
            </motion.div>
          </div>
        </section>

        <section className="border-y border-border/70 bg-surface/60">
          <div className="mx-auto max-w-6xl px-4 py-14 sm:px-6">
            <Reveal>
              <p className="text-sm font-bold uppercase tracking-wide text-primary">Ce que Sukufe fait pour vous</p>
              <h2 className="mt-2 text-3xl font-bold text-text">Tout le suivi scolaire, au même endroit</h2>
              <p className="mt-3 max-w-3xl text-text-muted">Pas seulement une démo : un outil de travail pour l’administration, les enseignants, les parents et les élèves, avec des chiffres calculés automatiquement.</p>
            </Reveal>
            <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              {points.map((point, index) => {
                const Icon = point.icon
                return (
                  <Reveal key={point.titre} delai={index * 0.06}>
                    <Card className="h-full transition-transform duration-200 hover:-translate-y-1">
                      <div className="flex h-11 w-11 items-center justify-center rounded-field bg-primary-soft text-primary">
                        <Icon size={22} aria-hidden="true" />
                      </div>
                      <h3 className="mt-4 text-lg font-bold text-text">{point.titre}</h3>
                      <p className="mt-2 text-sm leading-relaxed text-text-muted">{point.texte}</p>
                    </Card>
                  </Reveal>
                )
              })}
            </div>
          </div>
        </section>

        <section className="mx-auto max-w-6xl px-4 py-14 sm:px-6">
          <Reveal>
            <p className="text-sm font-bold uppercase tracking-wide text-primary">Comment ça marche</p>
            <h2 className="mt-2 text-3xl font-bold text-text">Trois étapes, du cahier au reçu</h2>
          </Reveal>
          <div className="mt-8 grid gap-4 lg:grid-cols-3">
            {etapes.map((etape, index) => {
              const Icon = etape.icon
              return (
                <Reveal key={etape.numero} delai={index * 0.07}>
                  <Card className="h-full">
                    <div className="flex items-center gap-3">
                      <div className="flex h-10 w-10 items-center justify-center rounded-full bg-primary text-sm font-bold text-white">{etape.numero}</div>
                      <Icon size={20} className="text-primary" aria-hidden="true" />
                    </div>
                    <h3 className="mt-4 text-lg font-bold text-text">{etape.titre}</h3>
                    <p className="mt-2 text-sm leading-relaxed text-text-muted">{etape.texte}</p>
                  </Card>
                </Reveal>
              )
            })}
          </div>
        </section>

        <section className="border-y border-border/70 bg-surface/60">
          <div className="mx-auto max-w-6xl px-4 py-14 sm:px-6">
            <Reveal>
              <p className="text-sm font-bold uppercase tracking-wide text-primary">Comptes et accès</p>
              <h2 className="mt-2 text-3xl font-bold text-text">Inscription, comptes et connexion, simplement</h2>
              <p className="mt-3 max-w-3xl text-text-muted">L’école garde la main : les comptes élèves/parents sont créés automatiquement et les identifiants sont affichés une seule fois pour être remis à la bonne personne.</p>
            </Reveal>
            <div className="mt-8 grid gap-4 lg:grid-cols-3">
              {comptes.map((bloc, index) => (
                <Reveal key={bloc.titre} delai={index * 0.06}>
                  <Card className="h-full">
                    <h3 className="text-base font-bold text-text">{bloc.titre}</h3>
                    <p className="mt-2 text-sm leading-relaxed text-text-muted">{bloc.texte}</p>
                  </Card>
                </Reveal>
              ))}
            </div>
            <Reveal delai={0.12}>
              <div className="mt-6 rounded-card border border-border bg-bg p-5 text-sm text-text-muted">
                <p><span className="font-semibold text-text">Inscription école :</span> le responsable renseigne le nom de l’école et ses coordonnées, puis obtient son espace d’essai (30 jours).</p>
                <p className="mt-2"><span className="font-semibold text-text">Enrôlement élèves/parents :</span> à l’inscription ou à l’import, l’élève reçoit un matricule/compte ; lors de la liaison, le parent reçoit un compte lié à son téléphone (réutilisé pour la fratrie).</p>
                <p className="mt-2"><span className="font-semibold text-text">Connexion :</span> direction/équipe par identifiant choisi, élève par matricule, parent par téléphone — chacun arrive sur son espace.</p>
              </div>
            </Reveal>
          </div>
        </section>

        <section className="mx-auto max-w-6xl px-4 py-14 sm:px-6">
          <Reveal>
            <p className="text-sm font-bold uppercase tracking-wide text-primary">Aperçu du produit</p>
            <h2 className="mt-2 text-3xl font-bold text-text">Des écrans concrets, par rôle</h2>
          </Reveal>
          <div className="mt-8 grid gap-6 lg:grid-cols-3">
            {captures.map((capture, index) => (
              <Reveal key={capture.titre} delai={index * 0.06}>
                <figure className="overflow-hidden rounded-card border border-border bg-surface">
                  <img src={capture.src} alt={capture.titre} className="w-full border-b border-border bg-bg" loading="lazy" />
                  <figcaption className="p-4">
                    <p className="font-bold text-text">{capture.titre}</p>
                    <p className="mt-1 text-sm text-text-muted">{capture.texte}</p>
                  </figcaption>
                </figure>
              </Reveal>
            ))}
          </div>
        </section>

        <section className="border-y border-border/70 bg-surface/60">
          <div className="mx-auto max-w-6xl px-4 py-14 sm:px-6">
            <Reveal>
              <p className="text-sm font-bold uppercase tracking-wide text-primary">Par rôle</p>
              <h2 className="mt-2 text-3xl font-bold text-text">Ce que chaque personne peut faire</h2>
            </Reveal>
            <div className="mt-8 grid gap-4 lg:grid-cols-3">
              {parcours.map((bloc, index) => (
                <Reveal key={bloc.role} delai={index * 0.06}>
                  <Card className="h-full">
                    <h3 className="text-base font-bold text-text">{bloc.role}</h3>
                    <ul className="mt-3 space-y-2 text-sm text-text-muted">
                      {bloc.points.map((p) => (
                        <li key={p} className="flex gap-2"><span className="mt-1 h-1.5 w-1.5 shrink-0 rounded-full bg-primary" aria-hidden="true" />{p}</li>
                      ))}
                    </ul>
                  </Card>
                </Reveal>
              ))}
            </div>
          </div>
        </section>

        <section className="mx-auto max-w-6xl px-4 py-14 sm:px-6">
          <Reveal>
            <Card className="border-primary/20 bg-primary-soft/40">
              <div className="flex flex-col gap-6 md:flex-row md:items-center md:justify-between">
                <div>
                  <p className="text-sm font-bold uppercase tracking-wide text-primary">Essayez maintenant</p>
                  <h2 className="mt-2 text-2xl font-bold text-text">Voir une école en fonctionnement</h2>
                  <p className="mt-2 max-w-2xl text-sm text-text-muted">
                    La démo instantanée ouvre une école fictive déjà remplie (élèves, paiements, notes, bulletin, présences, messages, enseignants). Sans compte, sans mot de passe.
                  </p>
                </div>
                <div className="flex shrink-0 flex-col gap-3 sm:flex-row">
                  <Link to="/demo"><Button icon={ArrowRight}>Ouvrir la démo</Button></Link>
                  <Link to="/inscription-demo"><Button variant="secondary">Créer mon espace (30 jours)</Button></Link>
                </div>
              </div>
            </Card>
          </Reveal>
        </section>
      </main>

      <SiteFooter />
    </div>
  )
}
