import { useState } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useToast } from '../../../app/toast-context.js'
import { Button } from '../../../components/ui/Button.jsx'
import { FormField } from '../../../components/ui/FormField.jsx'
import { Input } from '../../../components/ui/Input.jsx'
import { Modal } from '../../../components/ui/Modal.jsx'
import { messageErreur } from '../../../lib/api/erreur.js'
import { creerTuteur, lierTuteur } from '../guardiansApi.js'

/**
 * @param {{ open: boolean, onClose: () => void, studentId: string, onAccount: (compte: object) => void }} props
 */
export function LinkGuardianModal({ open, onClose, studentId, onAccount }) {
  const { notify } = useToast()
  const queryClient = useQueryClient()
  const [nom, setNom] = useState('')
  const [telephone, setTelephone] = useState('')
  const [email, setEmail] = useState('')
  const [guardianId, setGuardianId] = useState('')

  const creation = useMutation({
    mutationFn: creerTuteur,
    onSuccess: (tuteur) => {
      setGuardianId(tuteur.id)
      notify('success', 'Parent créé. Liez-le maintenant à l’élève.')
    },
    onError: (erreur) => notify('error', messageErreur(erreur)),
  })

  const liaison = useMutation({
    mutationFn: (id) => lierTuteur(studentId, { guardian_id: id, is_primary: true }),
    onSuccess: (lien) => {
      notify('success', 'Parent lié à l’élève.')
      queryClient.invalidateQueries({ queryKey: ['student', studentId, 'guardians'] })
      if (lien.account) onAccount(lien.account)
      onClose()
    },
    onError: (erreur) => notify('error', messageErreur(erreur)),
  })

  const soumettre = () => {
    if (guardianId) {
      liaison.mutate(guardianId)
      return
    }
    if (!nom.trim() || !telephone.trim()) {
      notify('error', 'Le nom et le téléphone sont obligatoires.')
      return
    }
    creation.mutate({
      full_name: nom.trim(),
      phone: telephone.trim(),
      email: email.trim() || null,
      is_whatsapp: false,
    })
  }

  return (
    <Modal
      open={open}
      onClose={onClose}
      title="Lier un parent / créer un compte parent"
      size="lg"
      footer={
        <>
          <Button variant="secondary" onClick={onClose}>Annuler</Button>
          <Button loading={creation.isPending || liaison.isPending} onClick={soumettre}>
            {guardianId ? 'Lier à l’élève' : 'Créer le parent'}
          </Button>
        </>
      }
    >
      <div className="space-y-3">
        <p className="text-sm text-text-muted">
          Un compte parent est créé automatiquement (identifiant = téléphone) et réutilisé pour tous
          les enfants liés. Les identifiants sont affichés une seule fois après la liaison.
        </p>
        <FormField label="ID d'un parent existant (optionnel)" htmlFor="guardian-id">
          <Input
            id="guardian-id"
            value={guardianId}
            onChange={(e) => setGuardianId(e.target.value)}
            placeholder="Coller l'identifiant d'un parent déjà créé"
          />
        </FormField>
        {!guardianId ? (
          <>
            <FormField label="Nom complet du parent" htmlFor="guardian-name">
              <Input id="guardian-name" value={nom} onChange={(e) => setNom(e.target.value)} />
            </FormField>
            <FormField label="Téléphone" htmlFor="guardian-phone">
              <Input id="guardian-phone" value={telephone} onChange={(e) => setTelephone(e.target.value)} />
            </FormField>
            <FormField label="E-mail (optionnel)" htmlFor="guardian-email">
              <Input id="guardian-email" value={email} onChange={(e) => setEmail(e.target.value)} />
            </FormField>
          </>
        ) : null}
      </div>
    </Modal>
  )
}
