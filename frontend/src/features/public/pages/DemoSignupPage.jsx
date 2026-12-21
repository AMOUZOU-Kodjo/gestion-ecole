import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { motion } from 'framer-motion'
import { Copy, Mail, MessageCircle } from 'lucide-react'
import { api } from '../../../lib/api/client.js'
import { messageErreur } from '../../../lib/api/erreur.js'
import { useToast } from '../../../app/toast-context.js'
import { Button } from '../../../components/ui/Button.jsx'
import { Card } from '../../../components/ui/Card.jsx'
import { FormField } from '../../../components/ui/FormField.jsx'
import { Input } from '../../../components/ui/Input.jsx'

const EMAIL = 'phipsipy@gmail.com'
const MAILTO_URL = `mailto:${EMAIL}?subject=${encodeURIComponent('Demande de démo Sukufe (30 jours)')}&body=${encodeURIComponent("Bonjour, je souhaite activer une démo de 30 jours de Sukufe pour mon école.\n\nNom de l'école : \nVille : \nTéléphone : \n\nMerci.")}`
const WHATSAPP_URL = `https://wa.me/22891038727?text=${encodeURIComponent('Bonjour, je souhaite une démo de 30 jours de Sukufe pour mon école.')}`

const schema = z.object({
  school_name: z.string().trim().min(1, "Le nom de l'école est obligatoire."),
  school_address: z.string().trim().optional(),
  school_phone: z.string().trim().optional(),
  director_name: z.string().trim().min(1, 'Le nom du directeur est obligatoire.'),
  director_email: z.string().trim().email('Adresse e-mail invalide.'),
  director_phone: z.string().trim().optional(),
  password: z.string().min(8, 'Le mot de passe doit contenir au moins 8 caractères.'),
})

const fadeUp = {
  hidden: { opacity: 0, y: 24 },
  show: (d = 0) => ({ opacity: 1, y: 0, transition: { duration: 0.5, ease: 'easeOut', delay: d } }),
}

export function DemoSignupPage() {
  const { notify } = useToast()
  const [resultat, setResultat] = useState(null)
  const formulaire = useForm({
    resolver: zodResolver(schema),
    defaultValues: {
      school_name: '',
      school_address: '',
      school_phone: '',
      director_name: '',
      director_email: '',
      director_phone: '',
      password: '',
    },
  })

  const copier = async (texte) => {
    try {
      await navigator.clipboard.writeText(texte)
      notify('success', 'Copié.')
    } catch {
      notify('error', 'Copie impossible. Copiez manuellement.')
    }
  }

  const soumettre = async (donnees) => {
    try {
      const reponse = await api.post('/public/demo-signup', {
        ...donnees,
        school_address: donnees.school_address || null,
        school_phone: donnees.school_phone || null,
        director_phone: donnees.director_phone || null,
      })
      setResultat(reponse)
      notify('success', 'Espace démo créé pour 30 jours.')
    } catch (erreur) {
      notify('error', messageErreur(erreur, "Impossible de créer l'espace démo."))
    }
  }

  return (
    <div className="min-h-screen bg-bg">
      <header className="sticky top-0 z-30 border-b border-border/80 bg-surface/95 backdrop-blur">
        <div className="mx-auto flex max-w-5xl items-center justify-between gap-4 px-4 py-3 sm:px-6">
          <Link to="/" className="flex items-center gap-3" aria-label="Accueil Sukufe">
            <img src="/logo.png" alt="Sukufe" className="h-12 w-auto max-w-[160px] object-contain sm:h-14" />
          </Link>
          <Link to="/connexion" className="text-sm font-semibold text-primary underline">Se connecter</Link>
        </div>
      </header>

      <main className="mx-auto max-w-5xl px-4 py-10 sm:px-6">
        <div className="grid gap-8 lg:grid-cols-2">
          <motion.div variants={fadeUp} initial="hidden" animate="show" custom={0}>
            <p className="text-sm font-semibold text-primary">Essai gratuit — 30 jours</p>
            <h1 className="mt-2 text-3xl font-bold text-text">Créer votre espace démo</h1>
            <p className="mt-3 text-base text-text-muted">
              Votre école, l&apos;année scolaire 2026-2027 et vos comptes de démonstration sont créés
              immédiatement. Après 30 jours, l&apos;espace passe en lecture seule jusqu&apos;à réactivation.
            </p>
            <div className="mt-6 rounded-box border border-border bg-surface p-4 text-sm text-text-muted">
              <p className="font-semibold text-text">Ce qui est créé</p>
              <ul className="mt-2 list-disc space-y-1 pl-5">
                <li>Votre école (essai 30 jours).</li>
                <li>Année scolaire 2026-2027.</li>
                <li>Compte directeur (celui que vous choisissez).</li>
                <li>Comptes démo : comptable, secrétaire, enseignant, parent.</li>
              </ul>
            </div>
            <div className="mt-6 flex flex-col gap-2 text-sm">
              <a href={MAILTO_URL} className="inline-flex items-center gap-2 text-primary underline">
                <Mail size={16} aria-hidden="true" /> {EMAIL}
              </a>
              <a href={WHATSAPP_URL} target="_blank" rel="noreferrer" className="inline-flex items-center gap-2 text-primary underline">
                <MessageCircle size={16} aria-hidden="true" /> WhatsApp : +228 91 03 87 27
              </a>
            </div>
          </motion.div>

          <motion.div variants={fadeUp} initial="hidden" animate="show" custom={0.12}>
            {!resultat ? (
              <Card>
                <form onSubmit={formulaire.handleSubmit(soumettre)} className="flex flex-col gap-4" noValidate>
                  <h2 className="text-xl font-bold text-text">Votre école</h2>
                  <FormField label="Nom de l'école" htmlFor="school_name" error={formulaire.formState.errors.school_name?.message}>
                    <Input id="school_name" {...formulaire.register('school_name')} />
                  </FormField>
                  <div className="grid gap-4 sm:grid-cols-2">
                    <FormField label="Adresse (optionnel)" htmlFor="school_address">
                      <Input id="school_address" {...formulaire.register('school_address')} />
                    </FormField>
                    <FormField label="Téléphone école (optionnel)" htmlFor="school_phone">
                      <Input id="school_phone" {...formulaire.register('school_phone')} />
                    </FormField>
                  </div>
                  <h2 className="pt-2 text-xl font-bold text-text">Compte directeur</h2>
                  <FormField label="Nom complet" htmlFor="director_name" error={formulaire.formState.errors.director_name?.message}>
                    <Input id="director_name" {...formulaire.register('director_name')} />
                  </FormField>
                  <FormField label="E-mail" htmlFor="director_email" error={formulaire.formState.errors.director_email?.message}>
                    <Input id="director_email" type="email" autoComplete="email" {...formulaire.register('director_email')} />
                  </FormField>
                  <FormField label="Téléphone (optionnel)" htmlFor="director_phone">
                    <Input id="director_phone" {...formulaire.register('director_phone')} />
                  </FormField>
                  <FormField label="Mot de passe" htmlFor="password" error={formulaire.formState.errors.password?.message} hint="Au moins 8 caractères.">
                    <Input id="password" type="password" autoComplete="new-password" {...formulaire.register('password')} />
                  </FormField>
                  <Button type="submit" loading={formulaire.formState.isSubmitting} className="w-full">
                    Créer mon espace démo
                  </Button>
                </form>
              </Card>
            ) : (
              <Card>
                <h2 className="text-xl font-bold text-text">Espace démo créé</h2>
                <p className="mt-2 text-sm text-text-muted">
                  Copiez ces identifiants maintenant. Les mots de passe des comptes démo ne seront plus affichés.
                </p>
                <div className="mt-4 space-y-3">
                  {resultat.demo_accounts.map((compte) => (
                    <div key={compte.identifier} className="rounded-field border border-border bg-bg p-3">
                      <div className="flex items-start justify-between gap-3">
                        <div className="min-w-0">
                          <p className="text-sm font-bold text-text">{compte.role}</p>
                          <p className="truncate text-sm text-text-muted">{compte.full_name}</p>
                          <p className="mt-1 text-sm"><span className="text-text-muted">Identifiant :</span> <span className="font-semibold">{compte.identifier}</span></p>
                          <p className="text-sm"><span className="text-text-muted">Mot de passe :</span> <span className="font-semibold">{compte.password}</span></p>
                        </div>
                        <button type="button" className="rounded-field p-2 text-primary hover:bg-primary-soft" aria-label={`Copier ${compte.role}`} onClick={() => copier(`${compte.identifier} / ${compte.password}`)}>
                          <Copy size={16} aria-hidden="true" />
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
                <div className="mt-5 flex gap-3">
                  <Link to="/connexion" className="w-full"><Button className="w-full">Aller à la connexion</Button></Link>
                </div>
              </Card>
            )}
          </motion.div>
        </div>
      </main>

      <footer className="border-t border-border bg-surface">
        <div className="mx-auto flex max-w-5xl flex-col items-center justify-between gap-4 px-4 py-6 text-sm text-text-muted sm:flex-row sm:px-6">
          <div className="flex items-center gap-3">
            <img src="/logo.png" alt="Sukufe" className="h-10 w-auto max-w-[140px] object-contain" />
            <span>La gestion scolaire claire, du cahier au reçu.</span>
          </div>
          <p>© {new Date().getFullYear()} Sukufe</p>
        </div>
      </footer>
    </div>
  )
}
