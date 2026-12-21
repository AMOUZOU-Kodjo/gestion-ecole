import { useEffect } from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { Button } from '../../../components/ui/Button.jsx'
import { FormField } from '../../../components/ui/FormField.jsx'
import { Input } from '../../../components/ui/Input.jsx'
import { Select } from '../../../components/ui/Select.jsx'
import { useAnnees, useClasses } from '../../../hooks/useReferenceData.js'
import { schemaEleve } from '../schemas.js'

const optionsSexe = [
  { value: '', label: 'Non renseigné' },
  { value: 'F', label: 'Féminin' },
  { value: 'M', label: 'Masculin' },
]

const optionsStatut = [
  { value: 'enrolled', label: 'Inscrit' },
  { value: 'transferred', label: 'Transféré' },
  { value: 'dropped', label: 'Abandonné' },
]

/**
 * @param {{
 *   onSubmit: (donnees: object) => Promise<void> | void,
 *   onCancel: () => void,
 *   submitting?: boolean,
 * }} props
 */
export function StudentForm({ onSubmit, onCancel, submitting = false }) {
  const annees = useAnnees()
  const formulaire = useForm({
    resolver: zodResolver(schemaEleve),
    defaultValues: {
      last_name: '',
      first_name: '',
      birth_date: '',
      sex: '',
      academic_year_id: '',
      classroom_id: '',
      status: 'enrolled',
    },
  })

  // eslint-disable-next-line react-hooks/incompatible-library -- react-hook-form watch() est intentionnel.
  const anneeId = formulaire.watch('academic_year_id')
  const classes = useClasses(anneeId || undefined)

  useEffect(() => {
    const anneesListe = annees.data?.items || []
    const courante = anneesListe.find((annee) => annee.is_current) || anneesListe[0]
    if (courante && !formulaire.getValues('academic_year_id')) {
      formulaire.setValue('academic_year_id', courante.id, { shouldValidate: true })
    }
  }, [annees.data, formulaire])

  useEffect(() => {
    formulaire.setValue('classroom_id', '')
  }, [anneeId, formulaire])

  const erreurs = formulaire.formState.errors
  const anneesOptions = (annees.data?.items || []).map((annee) => ({
    value: annee.id,
    label: annee.is_current ? `${annee.label} (courante)` : annee.label,
  }))
  const classesOptions = (classes.data?.items || []).map((classe) => ({
    value: classe.id,
    label: classe.name,
  }))

  return (
    <form onSubmit={formulaire.handleSubmit(onSubmit)} className="flex flex-col gap-4" noValidate>
      <div className="grid gap-4 sm:grid-cols-2">
        <FormField label="Nom" htmlFor="student-last-name" error={erreurs.last_name?.message}>
          <Input
            id="student-last-name"
            autoComplete="family-name"
            invalid={Boolean(erreurs.last_name)}
            {...formulaire.register('last_name')}
          />
        </FormField>
        <FormField label="Prénom" htmlFor="student-first-name" error={erreurs.first_name?.message}>
          <Input
            id="student-first-name"
            autoComplete="given-name"
            invalid={Boolean(erreurs.first_name)}
            {...formulaire.register('first_name')}
          />
        </FormField>
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        <FormField label="Date de naissance" htmlFor="student-birth-date" error={erreurs.birth_date?.message}>
          <Input id="student-birth-date" type="date" {...formulaire.register('birth_date')} />
        </FormField>
        <FormField label="Sexe" htmlFor="student-sex" error={erreurs.sex?.message}>
          <Select id="student-sex" options={optionsSexe} {...formulaire.register('sex')} />
        </FormField>
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        <FormField label="Année scolaire" htmlFor="student-year" error={erreurs.academic_year_id?.message}>
          <Select
            id="student-year"
            placeholder="Choisir une année"
            options={anneesOptions}
            {...formulaire.register('academic_year_id')}
          />
        </FormField>
        <FormField label="Classe" htmlFor="student-classroom" error={erreurs.classroom_id?.message}>
          <Select
            id="student-classroom"
            placeholder={anneeId ? 'Choisir une classe' : "Choisir d'abord une année"}
            options={classesOptions}
            disabled={!anneeId || classes.isLoading}
            {...formulaire.register('classroom_id')}
          />
        </FormField>
      </div>

      <FormField label="Statut" htmlFor="student-status" error={erreurs.status?.message}>
        <Select id="student-status" options={optionsStatut} {...formulaire.register('status')} />
      </FormField>

      <div className="flex flex-wrap justify-end gap-2 pt-2">
        <Button variant="secondary" onClick={onCancel}>
          Annuler
        </Button>
        <Button type="submit" loading={submitting}>
          Enregistrer l'élève
        </Button>
      </div>
    </form>
  )
}
