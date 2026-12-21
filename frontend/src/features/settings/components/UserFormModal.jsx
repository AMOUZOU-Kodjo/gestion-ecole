import { useEffect } from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { useToast } from '../../../app/toast-context.js'
import { Button } from '../../../components/ui/Button.jsx'
import { FormField } from '../../../components/ui/FormField.jsx'
import { Input } from '../../../components/ui/Input.jsx'
import { Modal } from '../../../components/ui/Modal.jsx'
import { Select } from '../../../components/ui/Select.jsx'
import { messageErreur } from '../../../lib/api/erreur.js'
import { useCreerUtilisateur, useModifierUtilisateur } from '../hooks.js'
import { ROLES_UTILISATEUR, schemaUtilisateur, schemaUtilisateurEdition } from '../schemas.js'

const VALEURS_VIDES = {
  full_name: '',
  email: '',
  phone: '',
  password: '',
  role: 'secretary',
  is_active: true,
}

/**
 * Création ou modification d'un utilisateur.
 * @param {{open: boolean, onClose: () => void, utilisateur?: object|null}} props
 */
export function UserFormModal({ open, onClose, utilisateur }) {
  const { notify } = useToast()
  const creation = useCreerUtilisateur()
  const modification = useModifierUtilisateur()
  const edition = Boolean(utilisateur)

  const formulaire = useForm({
    resolver: zodResolver(edition ? schemaUtilisateurEdition : schemaUtilisateur),
    defaultValues: VALEURS_VIDES,
  })

  useEffect(() => {
    if (!open) return
    formulaire.reset(
      edition
        ? {
            full_name: utilisateur.full_name ?? '',
            email: utilisateur.email ?? '',
            phone: utilisateur.phone ?? '',
            password: '',
            role: utilisateur.role ?? 'secretary',
            is_active: utilisateur.is_active ?? true,
          }
        : VALEURS_VIDES,
    )
  }, [open, edition, utilisateur, formulaire])

  async function soumettre(valeurs) {
    const corps = {
      full_name: valeurs.full_name.trim(),
      email: valeurs.email?.trim() || null,
      phone: valeurs.phone?.trim() || null,
      role: valeurs.role,
    }
    try {
      if (edition) {
        const payload = { id: utilisateur.id, ...corps, is_active: valeurs.is_active }
        if (valeurs.password?.trim()) payload.password = valeurs.password
        await modification.mutateAsync(payload)
        notify('success', 'Utilisateur mis à jour.')
      } else {
        await creation.mutateAsync({ ...corps, password: valeurs.password })
        notify('success', 'Utilisateur créé.')
      }
      onClose()
    } catch (erreur) {
      notify('error', messageErreur(erreur, "Impossible d'enregistrer l'utilisateur."))
    }
  }

  const enCours = creation.isPending || modification.isPending
  const { errors } = formulaire.formState

  return (
    <Modal
      open={open}
      onClose={onClose}
      title={edition ? 'Modifier l’utilisateur' : 'Nouvel utilisateur'}
      footer={
        <>
          <Button variant="secondary" onClick={onClose}>
            Annuler
          </Button>
          <Button type="submit" form="form-utilisateur" loading={enCours}>
            {edition ? 'Enregistrer' : 'Créer l’utilisateur'}
          </Button>
        </>
      }
    >
      <form id="form-utilisateur" className="space-y-4" onSubmit={formulaire.handleSubmit(soumettre)} noValidate>
        <FormField label="Nom complet" htmlFor="user-name" error={errors.full_name?.message}>
          <Input id="user-name" autoComplete="name" invalid={Boolean(errors.full_name)} {...formulaire.register('full_name')} />
        </FormField>
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <FormField label="E-mail" htmlFor="user-email" error={errors.email?.message}>
            <Input
              id="user-email"
              type="email"
              autoComplete="email"
              invalid={Boolean(errors.email)}
              {...formulaire.register('email')}
            />
          </FormField>
          <FormField label="Téléphone" htmlFor="user-phone" error={errors.phone?.message}>
            <Input id="user-phone" autoComplete="tel" invalid={Boolean(errors.phone)} {...formulaire.register('phone')} />
          </FormField>
        </div>
        <p className="-mt-2 text-sm text-text-muted">Au moins un e-mail ou un téléphone est requis.</p>
        <FormField label="Rôle" htmlFor="user-role" error={errors.role?.message}>
          <Select id="user-role" options={ROLES_UTILISATEUR} {...formulaire.register('role')} />
        </FormField>
        <FormField
          label={edition ? 'Nouveau mot de passe (facultatif)' : 'Mot de passe'}
          htmlFor="user-password"
          hint={edition ? 'Laissez vide pour conserver le mot de passe actuel.' : 'Au moins 8 caractères.'}
          error={errors.password?.message}
        >
          <Input
            id="user-password"
            type="password"
            autoComplete={edition ? 'new-password' : 'new-password'}
            invalid={Boolean(errors.password)}
            {...formulaire.register('password')}
          />
        </FormField>
        {edition ? (
          <label className="flex min-h-11 items-center gap-3 rounded-field border border-border px-3 py-2">
            <input type="checkbox" className="checkbox checkbox-sm" {...formulaire.register('is_active')} />
            <span className="text-sm font-semibold text-text">Compte actif</span>
          </label>
        ) : null}
      </form>
    </Modal>
  )
}
