import { useEffect } from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { useToast } from '../../../app/toast-context.js'
import { Button } from '../../../components/ui/Button.jsx'
import { Card } from '../../../components/ui/Card.jsx'
import { FormField } from '../../../components/ui/FormField.jsx'
import { Input } from '../../../components/ui/Input.jsx'
import { Skeleton } from '../../../components/ui/Skeleton.jsx'
import { Textarea } from '../../../components/ui/Textarea.jsx'
import { messageErreur } from '../../../lib/api/erreur.js'
import { useEcole, useModifierEcole } from '../hooks.js'
import { schemaEcole } from '../schemas.js'

/** Formulaire de modification du profil de l'école connectée. */
export function SchoolProfileForm() {
  const { notify } = useToast()
  const ecole = useEcole()
  const modification = useModifierEcole()

  const formulaire = useForm({
    resolver: zodResolver(schemaEcole),
    defaultValues: { name: '', logo_url: '', address: '', phone: '', receipt_header: '' },
  })

  useEffect(() => {
    if (!ecole.data) return
    formulaire.reset({
      name: ecole.data.name ?? '',
      logo_url: ecole.data.logo_url ?? '',
      address: ecole.data.address ?? '',
      phone: ecole.data.phone ?? '',
      receipt_header: ecole.data.receipt_header ?? '',
    })
  }, [ecole.data, formulaire])

  async function soumettre(valeurs) {
    try {
      await modification.mutateAsync({
        name: valeurs.name.trim(),
        logo_url: valeurs.logo_url?.trim() || null,
        address: valeurs.address?.trim() || null,
        phone: valeurs.phone?.trim() || null,
        receipt_header: valeurs.receipt_header?.trim() || null,
      })
      notify('success', 'Profil de l’école enregistré.')
    } catch (erreur) {
      notify('error', messageErreur(erreur, "Impossible d'enregistrer le profil de l'école."))
    }
  }

  if (ecole.isLoading) {
    return (
      <Card title="Profil de l’école">
        <Skeleton lignes={6} />
      </Card>
    )
  }

  if (ecole.isError) {
    return (
      <Card title="Profil de l’école">
        <p role="alert" className="text-sm text-danger">
          {messageErreur(ecole.error, "Impossible de charger le profil de l'école.")}
        </p>
      </Card>
    )
  }

  const { errors } = formulaire.formState

  return (
    <Card title="Profil de l’école">
      <form className="space-y-4" onSubmit={formulaire.handleSubmit(soumettre)} noValidate>
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          <FormField label="Nom de l’école" htmlFor="school-name" error={errors.name?.message}>
            <Input id="school-name" autoComplete="organization" invalid={Boolean(errors.name)} {...formulaire.register('name')} />
          </FormField>
          <FormField label="Téléphone" htmlFor="school-phone" error={errors.phone?.message}>
            <Input id="school-phone" autoComplete="tel" invalid={Boolean(errors.phone)} {...formulaire.register('phone')} />
          </FormField>
        </div>
        <FormField label="Adresse" htmlFor="school-address" error={errors.address?.message}>
          <Input id="school-address" autoComplete="street-address" invalid={Boolean(errors.address)} {...formulaire.register('address')} />
        </FormField>
        <FormField
          label="URL du logo"
          htmlFor="school-logo"
          hint="Lien vers une image publique (facultatif)."
          error={errors.logo_url?.message}
        >
          <Input id="school-logo" type="url" placeholder="https://…" invalid={Boolean(errors.logo_url)} {...formulaire.register('logo_url')} />
        </FormField>
        <FormField
          label="En-tête de reçu"
          htmlFor="school-receipt-header"
          hint="Texte affiché en haut des reçus (facultatif)."
          error={errors.receipt_header?.message}
        >
          <Textarea id="school-receipt-header" rows={3} {...formulaire.register('receipt_header')} />
        </FormField>
        <div className="flex justify-end">
          <Button type="submit" loading={modification.isPending}>
            Enregistrer
          </Button>
        </div>
      </form>
    </Card>
  )
}
