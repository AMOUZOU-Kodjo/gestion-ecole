import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { Button } from '../../../components/ui/Button.jsx'
import { FormField } from '../../../components/ui/FormField.jsx'
import { Input } from '../../../components/ui/Input.jsx'
import { schemaTypeFrais } from '../schemas.js'

/**
 * @param {{ onSubmit: (donnees: object) => Promise<void> | void, loading?: boolean }} props
 */
export function FeeTypeForm({ onSubmit, loading = false }) {
  const formulaire = useForm({
    resolver: zodResolver(schemaTypeFrais),
    defaultValues: { name: '', code: '' },
  })

  const erreurs = formulaire.formState.errors

  const soumettre = async (donnees) => {
    await onSubmit(donnees)
    formulaire.reset()
  }

  return (
    <form onSubmit={formulaire.handleSubmit(soumettre)} className="flex flex-col gap-4" noValidate>
      <FormField label="Nom du type de frais" htmlFor="fee-type-name" error={erreurs.name?.message}>
        <Input id="fee-type-name" placeholder="Ex. Scolarité" invalid={Boolean(erreurs.name)} {...formulaire.register('name')} />
      </FormField>
      <FormField label="Code" htmlFor="fee-type-code" error={erreurs.code?.message} hint="Code court unique (ex. SCOLARITE).">
        <Input id="fee-type-code" placeholder="SCOLARITE" invalid={Boolean(erreurs.code)} {...formulaire.register('code')} />
      </FormField>
      <div className="flex justify-end">
        <Button type="submit" loading={loading}>
          Créer le type
        </Button>
      </div>
    </form>
  )
}
