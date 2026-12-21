import { useEffect } from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { Button } from '../../../components/ui/Button.jsx'
import { FormField } from '../../../components/ui/FormField.jsx'
import { Input } from '../../../components/ui/Input.jsx'
import { Modal } from '../../../components/ui/Modal.jsx'
import { Select } from '../../../components/ui/Select.jsx'
import { Textarea } from '../../../components/ui/Textarea.jsx'
import { MessageIcon } from '../../../components/ui/icons.js'
import { schemaPreparationRelance } from '../schemas.js'

/**
 * Prépare des relances (texte + lien WhatsApp). Aucun envoi automatique.
 * @param {{
 *   open: boolean,
 *   onClose: () => void,
 *   onSubmit: (valeurs: object) => Promise<void>,
 *   loading: boolean,
 *   modeles: Array<{id: string, name: string, body: string}>,
 *   nbSelectionnes: number,
 *   filtres: object,
 * }} props
 */
export function PrepareReminderModal({ open, onClose, onSubmit, loading, modeles, nbSelectionnes, filtres }) {
  const {
    register,
    handleSubmit,
    reset,
    watch,
    setValue,
    formState: { errors },
  } = useForm({
    resolver: zodResolver(schemaPreparationRelance),
    defaultValues: {
      template_id: '',
      body: '',
      channel: 'whatsapp',
      min_days_late: filtres.min_days_late || 0,
      min_amount: filtres.min_amount || '',
      max_amount: filtres.max_amount || '',
      limit: 200,
    },
  })

  // eslint-disable-next-line react-hooks/incompatible-library -- react-hook-form watch() est intentionnel.
  const templateId = watch('template_id')
  useEffect(() => {
    if (!templateId) return
    const modele = modeles.find((m) => m.id === templateId)
    if (modele) setValue('body', modele.body)
  }, [templateId, modeles, setValue])

  useEffect(() => {
    if (open) {
      reset({
        template_id: '',
        body: '',
        channel: 'whatsapp',
        min_days_late: filtres.min_days_late || 0,
        min_amount: filtres.min_amount || '',
        max_amount: filtres.max_amount || '',
        limit: 200,
      })
    }
  }, [open, filtres, reset])

  const soumettre = handleSubmit(async (valeurs) => {
    const corps = {
      ...valeurs,
      // Les filtres académiques actifs sont réutilisés pour la préparation groupée.
      academic_year_id: filtres.academic_year_id || undefined,
      classroom_id: filtres.classroom_id || undefined,
      level_id: filtres.level_id || undefined,
      template_id: valeurs.template_id || undefined,
      body: valeurs.body || undefined,
      min_amount: valeurs.min_amount || undefined,
      max_amount: valeurs.max_amount || undefined,
    }
    await onSubmit(corps)
  })

  return (
    <Modal
      open={open}
      onClose={onClose}
      title="Préparer des relances"
      size="lg"
      footer={
        <>
          <Button variant="secondary" onClick={onClose}>
            Annuler
          </Button>
          <Button icon={MessageIcon} onClick={soumettre} loading={loading}>
            Préparer
          </Button>
        </>
      }
    >
      <form className="space-y-4" onSubmit={soumettre}>
        <p className="rounded-field bg-primary-soft px-3 py-2 text-sm text-primary">
          {nbSelectionnes > 0
            ? `${nbSelectionnes} élève(s) sélectionné(s) recevront une relance préparée.`
            : 'Aucun élève sélectionné : la préparation utilisera les filtres actifs (groupée).'}
          {' '}Aucun message n’est envoyé automatiquement.
        </p>

        <div className="grid gap-4 sm:grid-cols-2">
          <FormField label="Canal" htmlFor="reminder-channel" error={errors.channel?.message}>
            <Select
              id="reminder-channel"
              {...register('channel')}
              options={[
                { value: 'whatsapp', label: 'WhatsApp' },
                { value: 'sms', label: 'SMS' },
              ]}
            />
          </FormField>
          <FormField label="Modèle (optionnel)" htmlFor="reminder-template" hint="Le texte du modèle remplit le message.">
            <Select
              id="reminder-template"
              value={templateId || ''}
              onChange={(e) => setValue('template_id', e.target.value)}
              placeholder="Sans modèle"
              options={modeles.map((m) => ({ value: m.id, label: m.name }))}
            />
          </FormField>
        </div>

        <FormField
          label="Message (optionnel si un modèle est choisi)"
          htmlFor="reminder-body"
          error={errors.body?.message}
          hint="Variables possibles : {nom_parent}, {nom_eleve}, {montant}, {echeance}, {ecole}."
        >
          <Textarea id="reminder-body" rows={5} {...register('body')} placeholder="Bonjour {nom_parent}..." />
        </FormField>

        <div className="grid gap-4 sm:grid-cols-3">
          <FormField label="Retard minimum (jours)" htmlFor="reminder-min-days" error={errors.min_days_late?.message}>
            <Input id="reminder-min-days" type="number" min="0" inputMode="numeric" {...register('min_days_late')} />
          </FormField>
          <FormField label="Montant minimum (FCFA)" htmlFor="reminder-min-amount" error={errors.min_amount?.message}>
            <Input id="reminder-min-amount" type="number" min="1" inputMode="numeric" {...register('min_amount')} />
          </FormField>
          <FormField label="Montant maximum (FCFA)" htmlFor="reminder-max-amount" error={errors.max_amount?.message}>
            <Input id="reminder-max-amount" type="number" min="1" inputMode="numeric" {...register('max_amount')} />
          </FormField>
        </div>
        <FormField label="Limite" htmlFor="reminder-limit" error={errors.limit?.message} hint="Nombre maximum de relances préparées.">
          <Input id="reminder-limit" type="number" min="1" max="500" inputMode="numeric" {...register('limit')} />
        </FormField>
      </form>
    </Modal>
  )
}
