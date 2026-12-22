import { Navigate, useNavigate, useSearchParams } from 'react-router-dom'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { useAuth } from '../../../app/auth-context.js'
import { useToast } from '../../../app/toast-context.js'
import { messageErreur } from '../../../lib/api/erreur.js'
import { reinitialiserMotDePasse } from '../api.js'
import { SiteFooter } from '../../../components/layout/SiteFooter.jsx'
import { Button } from '../../../components/ui/Button.jsx'
import { Card } from '../../../components/ui/Card.jsx'
import { ErrorState } from '../../../components/ui/ErrorState.jsx'
import { FormField } from '../../../components/ui/FormField.jsx'
import { Input } from '../../../components/ui/Input.jsx'

const schema = z
  .object({
    motDePasse: z.string().min(8, 'Au moins 8 caractères.'),
    confirmation: z.string().min(1, 'Confirmez le mot de passe.'),
  })
  .refine((donnees) => donnees.motDePasse === donnees.confirmation, {
    message: 'Les mots de passe ne correspondent pas.',
    path: ['confirmation'],
  })

export function ResetPasswordPage() {
  const [parametres] = useSearchParams()
  const navigate = useNavigate()
  const { utilisateur } = useAuth()
  const { notify } = useToast()
  const jeton = parametres.get('token')
  const formulaire = useForm({
    resolver: zodResolver(schema),
    defaultValues: { motDePasse: '', confirmation: '' },
  })

  if (utilisateur) return <Navigate to="/tableau-de-bord" replace />

  const soumettre = async (donnees) => {
    try {
      await reinitialiserMotDePasse(jeton, donnees.motDePasse)
      notify('success', 'Mot de passe mis à jour. Connectez-vous.')
      navigate('/connexion', { replace: true })
    } catch (erreur) {
      notify('error', messageErreur(erreur, 'Impossible de réinitialiser le mot de passe.'))
    }
  }

  return (
    <div className="flex min-h-screen flex-col bg-bg">
      <main className="flex flex-1 items-center justify-center p-4">
        <div className="w-full max-w-md">
          {jeton ? (
            <Card>
              <form onSubmit={formulaire.handleSubmit(soumettre)} className="flex flex-col gap-4" noValidate>
                <div>
                  <h1 className="text-xl font-bold text-text">Nouveau mot de passe</h1>
                  <p className="mt-1 text-sm text-text-muted">Choisissez un mot de passe d’au moins 8 caractères.</p>
                </div>
                <FormField label="Nouveau mot de passe" htmlFor="nouveau-mot-de-passe" error={formulaire.formState.errors.motDePasse?.message}>
                  <Input
                    id="nouveau-mot-de-passe"
                    type="password"
                    autoComplete="new-password"
                    invalid={Boolean(formulaire.formState.errors.motDePasse)}
                    {...formulaire.register('motDePasse')}
                  />
                </FormField>
                <FormField label="Confirmation" htmlFor="confirmation-mot-de-passe" error={formulaire.formState.errors.confirmation?.message}>
                  <Input
                    id="confirmation-mot-de-passe"
                    type="password"
                    autoComplete="new-password"
                    invalid={Boolean(formulaire.formState.errors.confirmation)}
                    {...formulaire.register('confirmation')}
                  />
                </FormField>
                <Button type="submit" loading={formulaire.formState.isSubmitting} className="w-full">
                  Enregistrer
                </Button>
              </form>
            </Card>
          ) : (
            <ErrorState
              title="Lien de réinitialisation incomplet"
              message="Le jeton de réinitialisation est absent. Demandez un nouveau lien depuis la connexion."
            />
          )}
        </div>
      </main>
      <SiteFooter />
    </div>
  )
}
