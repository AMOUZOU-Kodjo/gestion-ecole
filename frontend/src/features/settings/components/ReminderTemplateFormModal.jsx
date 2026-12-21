import { useEffect } from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { useToast } from '../../../app/toast-context.js'
import { Button } from '../../../components/ui/Button.jsx'
import { FormField } from '../../../components/ui/FormField.jsx'
import { Input } from '../../../components/ui/Input.jsx'
import { Modal } from '../../../components/ui/Modal.jsx'
import { Textarea } from '../../../components/ui/Textarea.jsx'
import { messageErreur } from '../../../lib/api/erreur.js'
import { useCreateReminderTemplate, useUpdateReminderTemplate } from '../../../hooks/useReminderTemplates.js'
import { VARIABLES_MODELE_RELANCE, schemaModeleRelance } from '../schemas.js'

/**
 * Création ou modification d'un modèle de message de relance.
 * @param {{open: boolean, onClose: () => void, modele?: object|null}} props
 */
export function ReminderTemplateFormModal({ open, onClose, modele }) {
  const { notify } = useToast()
  const creation = useCreateReminderTemplate()
  const modification = useUpdateReminderTemplate()
  const edition = Boolean(modele)

  const formulaire = useForm({
    resolver: zodResolver(schemaModeleRelance),
    defaultValues: { name: '', body: '' },
  })

  useEffect(() => {
    if (!open) return
    formulaire.reset(
      edition
        ? { name: modele.name ?? '', body: modele.body ?? '' }
        : { name: '', body: '' },
    )
  }, [open, edition, modele, formulaire])

  async function soumettre(valeurs) {
    try {
      if (edition) {
        await modification.mutateAsync({ id: modele.id, name: valeurs.name.trim(), body: valeurs.body.trim() })
        notify('success', 'Modèle de message mis à jour.')
      } else {
        await creation.mutateAsync({ name: valeurs.name.trim(), body: valeurs.body.trim() })
        notify('success', 'Modèle de message créé.')
      }
      onClose()
    } catch (erreur) {
      notify('error', messageErreur(erreur, "Impossible d'enregistrer le modèle."))
    }
  }

  const enCours = creation.isPending || modification.isPending
  const { errors } = formulaire.formState

  return (
    <Modal
      open={open}
      onClose={onClose}
      title={edition ? 'Modifier le modèle' : 'Nouveau modèle de message'}
      size="lg"
      footer={
        <>
          <Button variant="secondary" onClick={onClose}>
            Annuler
          </Button>
          <Button type="submit" form="form-modele-relance" loading={enCours}>
            {edition ? 'Enregistrer' : 'Créer le modèle'}
          </Button>
        </>
      }
    >
      <form id="form-modele-relance" className="space-y-4" onSubmit={formulaire.handleSubmit(soumettre)} noValidate>
        <FormField label="Nom du modèle" htmlFor="template-name" error={errors.name?.message}>
          <Input
            id="template-name"
            placeholder="Ex. Relance aimable"
            invalid={Boolean(errors.name)}
            {...formulaire.register('name')}
          />
        </FormField>
        <FormField
          label="Message"
          htmlFor="template-body"
          error={errors.body?.message}
          hint="Vous pouvez insérer les variables ci-dessous dans le message."
        >
          <Textarea
            id="template-body"
            rows={6}
            placeholder="Bonjour {nom_parent}, le solde de {nom_eleve} est de {montant} FCFA…"
            invalid={Boolean(errors.body)}
            {...formulaire.register('body')}
          />
        </FormField>
        <div>
          <p className="text-sm font-semibold text-text">Variables disponibles</p>
          <div className="mt-2 flex flex-wrap gap-2">
            {VARIABLES_MODELE_RELANCE.map((variable) => (
              <code key={variable} className="rounded-field border border-border bg-bg px-2 py-1 text-xs text-text">
                {variable}
              </code>
            ))}
          </div>
        </div>
      </form>
    </Modal>
  )
}
