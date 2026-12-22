import { Link } from 'react-router-dom'
import { ArrowLeft } from 'lucide-react'
import { Card } from '../../../components/ui/Card.jsx'
import { SiteFooter } from '../../../components/layout/SiteFooter.jsx'

const EMAIL = 'phipsipy@gmail.com'
const WHATSAPP = '+228 91 03 87 27'

const NAV = [
  { slug: 'mentions-legales', label: 'Mentions légales' },
  { slug: 'confidentialite', label: 'Politique de confidentialité' },
  { slug: 'cgu', label: "Conditions générales d'utilisation" },
  { slug: 'cookies', label: 'Politique de cookies' },
]

const PAGES = {
  'mentions-legales': {
    titre: 'Mentions légales',
    intro: "Informations relatives à l'éditeur et à l'hébergement du service Sukufe.",
    sections: [
      {
        titre: "1. Éditeur du service",
        paragraphes: [
          'Sukufe est un service de gestion scolaire destiné aux écoles, accessible depuis sukufe.pages.dev.',
          'Sukufe est édité par son propriétaire, personne physique basée à Lomé (Togo). Le service n’est pas encore constitué en société.',
        ],
        liste: [
          'Éditeur : le propriétaire du site (nom civil non publié à ce jour).',
          'Statut : personne physique ; aucune immatriculation au registre du commerce à ce jour.',
          'Localisation : Lomé, République du Togo.',
          'Directeur de la publication : le propriétaire du site.',
        ],
      },
      {
        titre: '2. Contact',
        paragraphes: [
          `E-mail : ${EMAIL} · WhatsApp : ${WHATSAPP}.`,
          'Pour toute question relative au service, à un compte ou aux données, écrivez à l’adresse e-mail ci-dessus.',
        ],
      },
      {
        titre: '3. Hébergement et infrastructure',
        paragraphes: [
          "Les coordonnées contractuelles complètes des hébergeurs sont à compléter par l'éditeur. L'infrastructure technique utilisée est la suivante :",
        ],
        liste: [
          'Interface web : Cloudflare Pages.',
          'API applicative : Render (région Francfort, Allemagne).',
          'Base de données PostgreSQL : Neon.',
          'Stockage privé des fichiers et sauvegardes : Cloudflare R2.',
        ],
      },
      {
        titre: '4. Propriété intellectuelle',
        paragraphes: [
          'Le nom, le logo, l’interface, les textes et les composants de Sukufe sont protégés. Toute reproduction ou utilisation non autorisée est interdite.',
          'Les données saisies par une école (élèves, frais, paiements, notes) restent la propriété de cette école.',
        ],
      },
      {
        titre: '5. Responsabilité',
        paragraphes: [
          'Le service est fourni en l’état. Les espaces de démonstration contiennent des données fictives et ne doivent pas être utilisés comme données réelles.',
          'Chaque école est responsable de la confidentialité des identifiants de ses utilisateurs et de l’exactitude des informations saisies.',
        ],
      },
    ],
  },
  confidentialite: {
    titre: 'Politique de confidentialité',
    intro: 'Quelles données sont traitées, pourquoi, et qui peut y accéder.',
    sections: [
      {
        titre: '1. Données collectées',
        liste: [
          'Compte utilisateur : nom complet, adresse e-mail et/ou numéro de téléphone, mot de passe stocké sous forme hachée, rôle.',
          'Données scolaires : élèves (identité, matricule, classe, statut), parents/tuteurs, niveaux, classes, matières, notes, présences.',
          'Données financières : frais, échéances, remises, paiements, reçus, caisse et relances.',
          'Données techniques : journaux d’audit (action, acteur, date, adresse IP), messages et historique des envois.',
        ],
      },
      {
        titre: '2. Finalités du traitement',
        liste: [
          'Assurer la gestion quotidienne de l’école : inscriptions, frais, encaissements, reçus, notes, présences et communication.',
          'Offrir à chaque rôle un accès limité à ce qui le concerne.',
          'Sécuriser les opérations grâce au journal d’audit et à la traçabilité des écritures.',
        ],
      },
      {
        titre: '3. Destinataires et périmètre',
        paragraphes: [
          'Les données d’une école sont isolées de celles des autres écoles (isolation par école, contrôlée côté serveur à partir du jeton de session).',
          'Seuls les utilisateurs autorisés de l’école y accèdent selon leur rôle : direction, comptabilité, secrétariat, enseignants, parents et élèves. Un parent ou un élève ne voit que son propre périmètre.',
          'Les prestataires techniques (Cloudflare, Render, Neon) hébergent l’infrastructure et peuvent traiter les données uniquement pour le fonctionnement du service.',
          'Aucune donnée n’est vendue ni utilisée à des fins publicitaires.',
        ],
      },
      {
        titre: '4. Durée de conservation',
        liste: [
          'Espace en essai : 30 jours ; à l’échéance, l’écriture est bloquée mais la lecture et la connexion restent possibles.',
          'Après expiration de l’essai : conservation des données pendant 30 jours, puis suppression manuelle sur demande ou par procédure administrative.',
          'Sauvegardes chiffrées : 30 sauvegardes quotidiennes et 12 mensuelles au maximum.',
        ],
      },
      {
        titre: '5. Sécurité',
        paragraphes: [
          'Mots de passe hachés, jeton d’accès conservé en mémoire, jeton de rafraîchissement dans un cookie httpOnly, contrôle d’accès par rôle et par école, journalisation des écritures sensibles, sauvegardes chiffrées avant stockage.',
        ],
      },
      {
        titre: '6. Vos droits',
        paragraphes: [
          `Pour demander l’accès, la rectification ou la suppression de données vous concernant, contactez ${EMAIL}. Les demandes sont traitées par l’éditeur dans le cadre du droit applicable.`,
        ],
      },
    ],
  },
  cgu: {
    titre: "Conditions générales d'utilisation",
    intro: "Règles d'accès et d'utilisation du service Sukufe.",
    sections: [
      {
        titre: '1. Objet',
        paragraphes: [
          'Sukufe propose aux établissements scolaires un outil de gestion des élèves, des frais scolaires, des encaissements, des notes, des présences et de la communication avec les familles.',
        ],
      },
      {
        titre: '2. Accès au service',
        liste: [
          'La démo en un clic donne accès à un espace pré-rempli de données fictives, réinitialisé toutes les 3 heures, sans saisie d’identifiants.',
          'L’inscription démo ouvre un espace propre à l’école pour une période d’essai de 30 jours, avec l’année scolaire 2026-2027.',
          'L’accès à l’application authentifiée se fait avec un identifiant et un mot de passe attribués ou choisis selon le profil.',
        ],
      },
      {
        titre: '3. Comptes et responsabilités',
        liste: [
          'Les identifiants générés automatiquement (élèves, parents) sont affichés une seule fois : il appartient à l’école de les conserver et de les remettre aux personnes concernées.',
          'Aucun changement de mot de passe n’est imposé à la première connexion ; l’école est invitée à sensibiliser ses utilisateurs à la confidentialité de leurs accès.',
          'Chaque utilisateur est responsable des actions réalisées avec son compte.',
        ],
      },
      {
        titre: '4. Usage acceptable',
        paragraphes: [
          'Il est interdit de tenter d’accéder aux données d’une autre école, de contourner les contrôles d’accès, de saturer le service ou d’y déposer des contenus illicites.',
        ],
      },
      {
        titre: '5. Disponibilité et sauvegardes',
        paragraphes: [
          'Le service est fourni en l’état, sans engagement de niveau de disponibilité chiffré. Des sauvegardes chiffrées sont réalisées régulièrement ; l’école reste responsable de la vérification de ses données.',
        ],
      },
      {
        titre: '6. Fin de l’essai et résiliation',
        paragraphes: [
          'À l’expiration de la période d’essai, toute écriture métier est refusée ; la consultation et la connexion demeurent accessibles. Les données sont conservées 30 jours puis supprimées manuellement.',
          'Pour mettre fin à l’utilisation du service ou demander une suppression, écrivez à ' + EMAIL + '.',
        ],
      },
      {
        titre: '7. Droit applicable',
        paragraphes: [
          'Le service est édité depuis Lomé (Togo) ; le droit applicable est celui de la République du Togo. La juridiction compétente n’est pas précisée à ce jour.',
        ],
      },
    ],
  },
  cookies: {
    titre: 'Politique de cookies',
    intro: 'Les cookies et stockages locaux utilisés par Sukufe.',
    sections: [
      {
        titre: '1. Cookie de session (strictement nécessaire)',
        paragraphes: [
          'Sukufe utilise un cookie nommé refresh_token, déposé sur le chemin /api/v1/auth, pour maintenir la session sans conserver le jeton de rafraîchissement dans le navigateur.',
        ],
        liste: [
          'Attributs : httpOnly (inaccessible au JavaScript), SameSite=Lax, Secure en production.',
          'Durée de vie : 7 jours.',
          'Ce cookie est indispensable à la connexion ; il ne peut pas être refusé sans empêcher l’accès à l’application.',
        ],
      },
      {
        titre: '2. Stockage local de préférence',
        paragraphes: [
          'Un élément de localStorage mémorise uniquement l’état replié ou déplié de la barre latérale sur ordinateur. Il ne contient aucune donnée personnelle ni aucun jeton.',
        ],
      },
      {
        titre: '3. Traceurs',
        paragraphes: [
          'Sukufe n’utilise ni cookie publicitaire, ni cookie de mesure d’audience tiers, ni traceur de réseaux sociaux.',
        ],
      },
      {
        titre: '4. Gestion',
        paragraphes: [
          'Vous pouvez supprimer le cookie de session en vous déconnectant ou via les paramètres de votre navigateur ; la déconnexion supprime le cookie refresh_token.',
        ],
      },
    ],
  },
}

const LIEN_NAV = (actif) =>
  `block rounded-field px-3 py-2 text-sm no-underline transition-colors ${
    actif ? 'bg-primary-soft font-semibold text-primary' : 'text-text-muted hover:text-primary'
  }`

/** @param {{page: 'mentions-legales'|'confidentialite'|'cgu'|'cookies'}} props */
export function LegalPage({ page }) {
  const contenu = PAGES[page]
  const courant = NAV.find((entree) => entree.slug === page)

  return (
    <div className="flex min-h-screen flex-col bg-bg text-text">
      <header className="sticky top-0 z-20 border-b border-border/80 bg-surface/95 backdrop-blur">
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-4 py-3 sm:px-6">
          <Link to="/" className="flex items-center gap-3" aria-label="Accueil Sukufe">
            <img src="/logo.png" alt="Sukufe" className="h-12 w-auto max-w-[160px] object-contain" />
          </Link>
          <Link
            to="/"
            className="inline-flex items-center gap-2 text-sm font-semibold text-primary no-underline hover:text-primary/80"
          >
            <ArrowLeft size={16} aria-hidden="true" /> Retour à l’accueil
          </Link>
        </div>
      </header>

      <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-10 sm:px-6">
        <div className="grid gap-8 lg:grid-cols-[230px_1fr]">
          <nav aria-label="Pages légales" className="lg:sticky lg:top-24 lg:self-start">
            <Card className="p-3">
              <p className="px-3 pb-2 pt-1 text-xs font-bold uppercase tracking-wide text-text-muted">
                Informations légales
              </p>
              <div className="flex flex-wrap gap-1 lg:flex-col">
                {NAV.map((entree) => (
                  <Link
                    key={entree.slug}
                    to={`/${entree.slug}`}
                    className={LIEN_NAV(entree.slug === page)}
                  >
                    {entree.label}
                  </Link>
                ))}
              </div>
            </Card>
          </nav>

          <article className="space-y-6">
            <div>
              <h1 className="text-3xl font-bold text-text">{contenu.titre}</h1>
              <p className="mt-2 text-sm text-text-muted">{contenu.intro}</p>
              <p className="mt-1 text-xs text-text-muted">Dernière mise à jour : 22 décembre 2026.</p>
            </div>
            {contenu.sections.map((section) => (
              <Card key={section.titre}>
                <h2 className="text-lg font-bold text-text">{section.titre}</h2>
                {section.paragraphes?.map((texte) => (
                  <p key={texte} className="mt-3 text-sm leading-relaxed text-text-muted">
                    {texte}
                  </p>
                ))}
                {section.liste ? (
                  <ul className="mt-3 list-disc space-y-2 pl-5 text-sm leading-relaxed text-text-muted">
                    {section.liste.map((element) => (
                      <li key={element}>{element}</li>
                    ))}
                  </ul>
                ) : null}
              </Card>
            ))}
            <p className="text-xs text-text-muted">
              {courant?.label} · Une question ? Écrivez à{' '}
              <a className="font-medium text-primary no-underline hover:text-primary/80" href={`mailto:${EMAIL}`}>
                {EMAIL}
              </a>
              .
            </p>
          </article>
        </div>
      </main>

      <SiteFooter />
    </div>
  )
}
