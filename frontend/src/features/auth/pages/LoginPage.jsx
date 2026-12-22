import { useState } from 'react'
import { Navigate, useLocation, useNavigate } from 'react-router-dom'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { useAuth } from '../../../app/auth-context.js'
import { useToast } from '../../../app/toast-context.js'
import { useDisclosure } from '../../../hooks/useDisclosure.js'
import { messageErreur } from '../../../lib/api/erreur.js'
import { demanderReinitialisation } from '../api.js'
import { SiteFooter } from '../../../components/layout/SiteFooter.jsx'
import { Button } from '../../../components/ui/Button.jsx'
import { Card } from '../../../components/ui/Card.jsx'
import { FormField } from '../../../components/ui/FormField.jsx'
import { Input } from '../../../components/ui/Input.jsx'
import { Modal } from '../../../components/ui/Modal.jsx'
import { Spinner } from '../../../components/ui/Spinner.jsx'

const schemaConnexion = z.object({
  identifier: z.string().trim().min(1, 'Saisissez votre e-mail ou votre téléphone.'),
  password: z.string().min(1, 'Saisissez votre mot de passe.'),
})

const schemaOubli = z.object({
  identifier: z.string().trim().min(1, 'Saisissez votre e-mail ou votre téléphone.'),
})

export function LoginPage() {
  const { utilisateur, statut, connecter } = useAuth()
  const { notify } = useToast()
  const navigate = useNavigate()
  const emplacement = useLocation()
  const oubli = useDisclosure(false)
  const [envoiOubli, setEnvoiOubli] = useState(false)

  const formulaire = useForm({
    resolver: zodResolver(schemaConnexion),
    defaultValues: { identifier: '', password: '' },
  })
  const oubliFormulaire = useForm({
    resolver: zodResolver(schemaOubli),
    defaultValues: { identifier: '' },
  })

  if (statut === 'loading') return <Spinner label="Chargement…" />
  if (utilisateur) return <Navigate to={emplacement.state?.from || '/tableau-de-bord'} replace />

  const soumettre = async (donnees) => {
    try {
      await connecter(donnees.identifier, donnees.password)
      notify('success', 'Connexion réussie.')
      navigate(emplacement.state?.from || '/tableau-de-bord', { replace: true })
    } catch (erreur) {
      notify('error', messageErreur(erreur, 'Connexion impossible.'))
    }
  }

  const demanderLien = async (donnees) => {
    setEnvoiOubli(true)
    try {
      await demanderReinitialisation(donnees.identifier)
      notify('success', 'Si ce compte existe, un e-mail a été envoyé.')
      oubli.fermer()
      oubliFormulaire.reset()
    } catch (erreur) {
      notify('error', messageErreur(erreur))
    } finally {
      setEnvoiOubli(false)
    }
  }

  return (
    <div className="flex min-h-screen flex-col bg-bg">
      <main className="flex flex-1 items-center justify-center p-4">
        <div className="w-full max-w-md">
          <div className="mb-5 text-center">
            <h1 className="text-3xl font-bold text-primary">Gestion scolaire</h1>
            <p className="mt-1 text-sm text-text-muted">Élèves, frais et encaissements</p>
          </div>
          <Card>
            <form onSubmit={formulaire.handleSubmit(soumettre)} className="flex flex-col gap-4" noValidate>
              <h2 className="text-xl font-bold text-text">Connexion</h2>
              <FormField label="E-mail ou téléphone" htmlFor="identifiant" error={formulaire.formState.errors.identifier?.message}>
                <Input
                  id="identifiant"
                  autoComplete="username"
                  placeholder="vous@exemple.tg ou 90 00 00 00"
                  invalid={Boolean(formulaire.formState.errors.identifier)}
                  {...formulaire.register('identifier')}
                />
              </FormField>
              <FormField label="Mot de passe" htmlFor="mot-de-passe" error={formulaire.formState.errors.password?.message}>
                <Input
                  id="mot-de-passe"
                  type="password"
                  autoComplete="current-password"
                  invalid={Boolean(formulaire.formState.errors.password)}
                  {...formulaire.register('password')}
                />
              </FormField>
              <div className="text-right">
                <button type="button" onClick={oubli.ouvrir} className="text-sm font-semibold text-primary underline">
                  Mot de passe oublié ?
                </button>
              </div>
              <Button type="submit" loading={formulaire.formState.isSubmitting} className="w-full">
                Se connecter
              </Button>
            </form>
          </Card>
        </div>

        <Modal
          open={oubli.estOuvert}
          onClose={oubli.fermer}
          title="Réinitialiser le mot de passe"
          footer={
            <>
              <Button variant="secondary" onClick={oubli.fermer}>
                Annuler
              </Button>
              <Button
                loading={envoiOubli}
                onClick={oubliFormulaire.handleSubmit(demanderLien)}
                form="formulaire-oubli"
              >
                Envoyer le lien
              </Button>
            </>
          }
        >
          <form id="formulaire-oubli" onSubmit={oubliFormulaire.handleSubmit(demanderLien)} noValidate>
            <FormField
              label="E-mail ou téléphone"
              htmlFor="oubli-identifiant"
              error={oubliFormulaire.formState.errors.identifier?.message}
              hint="Un lien valable une heure sera envoyé si le compte existe."
            >
              <Input
                id="oubli-identifiant"
                autoComplete="username"
                invalid={Boolean(oubliFormulaire.formState.errors.identifier)}
                {...oubliFormulaire.register('identifier')}
              />
            </FormField>
          </form>
        </Modal>
      </main>
      <SiteFooter />
    </div>
  )
}
