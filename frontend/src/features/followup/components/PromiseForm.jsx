import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { Button } from '../../../components/ui/Button.jsx'
import { FormField } from '../../../components/ui/FormField.jsx'
import { Input } from '../../../components/ui/Input.jsx'
import { MoneyInput } from '../../../components/ui/MoneyInput.jsx'
import { Select } from '../../../components/ui/Select.jsx'
import { Textarea } from '../../../components/ui/Textarea.jsx'
import { PlusIcon } from '../../../components/ui/icons.js'
import { schemaPromesse } from '../schemas.js'

/**
 * Formulaire de création d'une promesse de paiement.
 * @param {{
 *   eleves: Array<{id: string, label: string}>,
 *   onSubmit: (valeurs: object) => Promise<void>,
 *   loading: boolean,
 *   peutGerer: boolean,
 * }} props
 */
export function PromiseForm({ eleves, onSubmit, loading, peutGerer }) {
  const {
    register,
    handleSubmit,
    reset,
    setValue,
    watch,
    formState: { errors },
  } = useForm({
    resolver: zodResolver(schemaPromesse),
    defaultValues: { student_id: '', promised_date: '', amount: null, note: '' },
  })

  // eslint-disable-next-line react-hooks/incompatible-library -- react-hook-form watch() est intentionnel.
  const montant = watch('amount')

  const soumettre = handleSubmit(async (valeurs) => {
    await onSubmit({ ...valeurs, note: valeurs.note || undefined })
    reset({ student_id: '', promised_date: '', amount: null, note: '' })
  })

  return (
    <form className="space-y-4" onSubmit={soumettre}>
      <div className="grid gap-4 sm:grid-cols-2">
        <FormField label="Élève" htmlFor="promise-student" error={errors.student_id?.message}>
          <Select
            id="promise-student"
            disabled={!peutGerer}
            {...register('student_id')}
            placeholder="Choisir un élève"
            options={eleves}
          />
        </FormField>
        <FormField label="Date promise" htmlFor="promise-date" error={errors.promised_date?.message}>
          <Input id="promise-date" type="date" disabled={!peutGerer} {...register('promised_date')} />
        </FormField>
      </div>
      <div className="grid gap-4 sm:grid-cols-2">
        <MoneyInput
          id="promise-amount"
          label="Montant promis"
          disabled={!peutGerer}
          value={montant ?? ''}
          onChange={(valeur) => setValue('amount', valeur, { shouldValidate: true, shouldDirty: true })}
          error={errors.amount?.message}
          placeholder="0"
        />
        <FormField label="Note (optionnel)" htmlFor="promise-note" error={errors.note?.message}>
          <Textarea id="promise-note" rows={2} disabled={!peutGerer} {...register('note')} placeholder="Contexte de la promesse" />
        </FormField>
      </div>
      {peutGerer ? (
        <Button type="submit" icon={PlusIcon} loading={loading}>
          Enregistrer la promesse
        </Button>
      ) : null}
    </form>
  )
}
