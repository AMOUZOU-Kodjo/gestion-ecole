import { useFieldArray, useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { Button } from '../../../components/ui/Button.jsx'
import { FormField } from '../../../components/ui/FormField.jsx'
import { Input } from '../../../components/ui/Input.jsx'
import { Select } from '../../../components/ui/Select.jsx'
import { PlusIcon, ArchiveIcon } from '../../../components/ui/icons.js'
import { useAnnees, useNiveaux, useTypesFrais } from '../../../hooks/useReferenceData.js'
import { schemaBareme } from '../schemas.js'

/**
 * @param {{ onSubmit: (donnees: object) => Promise<void> | void, loading?: boolean }} props
 */
export function FeeScheduleForm({ onSubmit, loading = false }) {
  const annees = useAnnees()
  const niveaux = useNiveaux()
  const typesFrais = useTypesFrais()

  const formulaire = useForm({
    resolver: zodResolver(schemaBareme),
    defaultValues: {
      academic_year_id: '',
      level_id: '',
      fee_type_id: '',
      total_amount: 0,
      lines: [{ rank: 0, due_date: '', amount: 0 }],
    },
  })

  const { fields, append, remove } = useFieldArray({ control: formulaire.control, name: 'lines' })
  const erreurs = formulaire.formState.errors

  const anneesOptions = (annees.data?.items || []).map((annee) => ({
    value: annee.id,
    label: annee.is_current ? `${annee.label} (courante)` : annee.label,
  }))
  const niveauxOptions = (niveaux.data?.items || []).map((niveau) => ({ value: niveau.id, label: niveau.name }))
  const typesOptions = (typesFrais.data?.items || []).map((type) => ({ value: type.id, label: `${type.name} (${type.code})` }))

  const soumettre = async (donnees) => {
    await onSubmit(donnees)
    formulaire.reset({
      academic_year_id: donnees.academic_year_id,
      level_id: donnees.level_id,
      fee_type_id: '',
      total_amount: 0,
      lines: [{ rank: 0, due_date: '', amount: 0 }],
    })
  }

  return (
    <form onSubmit={formulaire.handleSubmit(soumettre)} className="flex flex-col gap-4" noValidate>
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        <FormField label="Année scolaire" htmlFor="schedule-year" error={erreurs.academic_year_id?.message}>
          <Select id="schedule-year" placeholder="Choisir une année" options={anneesOptions} {...formulaire.register('academic_year_id')} />
        </FormField>
        <FormField label="Niveau" htmlFor="schedule-level" error={erreurs.level_id?.message}>
          <Select id="schedule-level" placeholder="Choisir un niveau" options={niveauxOptions} {...formulaire.register('level_id')} />
        </FormField>
        <FormField label="Type de frais" htmlFor="schedule-fee-type" error={erreurs.fee_type_id?.message}>
          <Select id="schedule-fee-type" placeholder="Choisir un type" options={typesOptions} {...formulaire.register('fee_type_id')} />
        </FormField>
      </div>

      <FormField
        label="Montant total (FCFA)"
        htmlFor="schedule-total"
        error={erreurs.total_amount?.message}
        hint="Le serveur vérifie que le total correspond à la somme des tranches."
      >
        <Input
          id="schedule-total"
          type="number"
          min="0"
          step="1"
          inputMode="numeric"
          invalid={Boolean(erreurs.total_amount)}
          {...formulaire.register('total_amount', { valueAsNumber: true })}
        />
      </FormField>

      <div className="flex flex-col gap-3">
        <div className="flex items-center justify-between gap-2">
          <div>
            <p className="text-sm font-semibold text-text">Tranches</p>
            <p className="text-sm text-text-muted">Ajoutez une ou plusieurs échéances.</p>
          </div>
          <Button
            type="button"
            variant="secondary"
            size="sm"
            icon={PlusIcon}
            onClick={() => append({ rank: fields.length, due_date: '', amount: 0 })}
          >
            Ajouter une tranche
          </Button>
        </div>
        {erreurs.lines?.message ? <p className="text-sm font-medium text-danger">{erreurs.lines.message}</p> : null}

        {fields.map((champ, index) => (
          <div key={champ.id} className="grid gap-3 rounded-box border border-border bg-bg p-3 sm:grid-cols-[100px_1fr_1fr_auto] sm:items-end">
            <FormField label="Rang" htmlFor={`line-rank-${index}`} error={erreurs.lines?.[index]?.rank?.message}>
              <Input
                id={`line-rank-${index}`}
                type="number"
                min="0"
                step="1"
                inputMode="numeric"
                {...formulaire.register(`lines.${index}.rank`, { valueAsNumber: true })}
              />
            </FormField>
            <FormField label="Date d'échéance" htmlFor={`line-date-${index}`} error={erreurs.lines?.[index]?.due_date?.message}>
              <Input id={`line-date-${index}`} type="date" {...formulaire.register(`lines.${index}.due_date`)} />
            </FormField>
            <FormField label="Montant (FCFA)" htmlFor={`line-amount-${index}`} error={erreurs.lines?.[index]?.amount?.message}>
              <Input
                id={`line-amount-${index}`}
                type="number"
                min="0"
                step="1"
                inputMode="numeric"
                {...formulaire.register(`lines.${index}.amount`, { valueAsNumber: true })}
              />
            </FormField>
            <div className="flex justify-end">
              <Button
                type="button"
                variant="ghost"
                size="sm"
                icon={ArchiveIcon}
                onClick={() => remove(index)}
                disabled={fields.length === 1}
                aria-label={`Supprimer la tranche ${index + 1}`}
              >
                Retirer
              </Button>
            </div>
          </div>
        ))}
      </div>

      <div className="flex justify-end">
        <Button type="submit" loading={loading}>
          Créer le barème
        </Button>
      </div>
    </form>
  )
}
