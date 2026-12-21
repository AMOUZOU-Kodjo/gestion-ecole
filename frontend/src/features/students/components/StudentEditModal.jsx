import { useEffect } from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { Button } from '../../../components/ui/Button.jsx'
import { FormField } from '../../../components/ui/FormField.jsx'
import { Input } from '../../../components/ui/Input.jsx'
import { Modal } from '../../../components/ui/Modal.jsx'
import { Select } from '../../../components/ui/Select.jsx'
import { schemaModificationEleve } from '../schemas.js'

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
 *   open: boolean,
 *   onClose: () => void,
 *   onSubmit: (donnees: object) => Promise<void> | void,
 *   eleve: import('../../../lib/api/types.js').Student | null,
 *   loading?: boolean,
 * }} props
 */
export function StudentEditModal({ open, onClose, onSubmit, eleve, loading = false }) {
  const formulaire = useForm({
    resolver: zodResolver(schemaModificationEleve),
    defaultValues: { last_name: '', first_name: '', birth_date: '', sex: '', status: 'enrolled', archive: false },
  })

  useEffect(() => {
    if (!eleve) return
    formulaire.reset({
      last_name: eleve.last_name || '',
      first_name: eleve.first_name || '',
      birth_date: eleve.birth_date || '',
      sex: eleve.sex || '',
      status: eleve.status || 'enrolled',
      archive: Boolean(eleve.archived_at),
    })
  }, [eleve, formulaire])

  const erreurs = formulaire.formState.errors

  return (
    <Modal
      open={open}
      onClose={onClose}
      title="Modifier l'élève"
      footer={
        <>
          <Button variant="secondary" onClick={onClose}>
            Annuler
          </Button>
          <Button onClick={formulaire.handleSubmit(onSubmit)} loading={loading}>
            Enregistrer
          </Button>
        </>
      }
    >
      <form className="flex flex-col gap-4" onSubmit={formulaire.handleSubmit(onSubmit)} noValidate>
        <p className="text-sm text-text-muted">
          Matricule : <span className="font-mono font-semibold text-text">{eleve?.matricule || '—'}</span> (non modifiable)
        </p>
        <div className="grid gap-4 sm:grid-cols-2">
          <FormField label="Nom" htmlFor="edit-last-name" error={erreurs.last_name?.message}>
            <Input id="edit-last-name" invalid={Boolean(erreurs.last_name)} {...formulaire.register('last_name')} />
          </FormField>
          <FormField label="Prénom" htmlFor="edit-first-name" error={erreurs.first_name?.message}>
            <Input id="edit-first-name" invalid={Boolean(erreurs.first_name)} {...formulaire.register('first_name')} />
          </FormField>
        </div>
        <div className="grid gap-4 sm:grid-cols-2">
          <FormField label="Date de naissance" htmlFor="edit-birth-date" error={erreurs.birth_date?.message}>
            <Input id="edit-birth-date" type="date" {...formulaire.register('birth_date')} />
          </FormField>
          <FormField label="Sexe" htmlFor="edit-sex" error={erreurs.sex?.message}>
            <Select id="edit-sex" options={optionsSexe} {...formulaire.register('sex')} />
          </FormField>
        </div>
        <FormField label="Statut" htmlFor="edit-status" error={erreurs.status?.message}>
          <Select id="edit-status" options={optionsStatut} {...formulaire.register('status')} />
        </FormField>
        <label className="flex min-h-11 items-center gap-3 text-sm text-text">
          <input
            type="checkbox"
            className="h-5 w-5 rounded border-border text-primary"
            {...formulaire.register('archive')}
          />
          <span>Archiver cet élève (masqué des listes par défaut)</span>
        </label>
      </form>
    </Modal>
  )
}
