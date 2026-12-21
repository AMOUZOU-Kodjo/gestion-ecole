import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { useToast } from '../../../app/toast-context.js'
import { useAuth } from '../../../app/auth-context.js'
import { Button } from '../../../components/ui/Button.jsx'
import { Card } from '../../../components/ui/Card.jsx'
import { EmptyState } from '../../../components/ui/EmptyState.jsx'
import { FormField } from '../../../components/ui/FormField.jsx'
import { Input } from '../../../components/ui/Input.jsx'
import { Modal } from '../../../components/ui/Modal.jsx'
import { PageHeader } from '../../../components/ui/PageHeader.jsx'
import { Pagination } from '../../../components/ui/Pagination.jsx'
import { Skeleton } from '../../../components/ui/Skeleton.jsx'
import { Table } from '../../../components/ui/Table.jsx'
import { Textarea } from '../../../components/ui/Textarea.jsx'
import { PlusIcon, SchoolIcon } from '../../../components/ui/icons.js'
import { messageErreur } from '../../../lib/api/erreur.js'
import { formatDateFr } from '../../../lib/format.js'
import { useCreerEcole, useEcoles } from '../hooks.js'

const schemaEcoleCreation = z.object({
  name: z.string().trim().min(1, 'Le nom de l’école est requis.').max(200, '200 caractères maximum.'),
  address: z.string().trim().max(500, '500 caractères maximum.').optional().or(z.literal('')),
  phone: z.string().trim().max(30, '30 caractères maximum.').optional().or(z.literal('')),
  receipt_header: z.string().trim().max(1000, '1000 caractères maximum.').optional().or(z.literal('')),
})

const PAGE_SIZE = 20

const COLONNES = [
  { key: 'name', header: 'École', render: (ligne) => <span className="font-semibold text-text">{ligne.name}</span> },
  { key: 'phone', header: 'Téléphone', render: (ligne) => ligne.phone || '—' },
  { key: 'address', header: 'Adresse', render: (ligne) => ligne.address || '—' },
  { key: 'created_at', header: 'Créée le', render: (ligne) => formatDateFr(ligne.created_at) },
]

/** Gestion des écoles (réservée au super-administrateur). */
export function SchoolsPage() {
  const { utilisateur } = useAuth()
  const { notify } = useToast()
  const [page, setPage] = useState(1)
  const [ouvert, setOuvert] = useState(false)
  const requete = useEcoles({ page, page_size: PAGE_SIZE })
  const creation = useCreerEcole()

  const formulaire = useForm({
    resolver: zodResolver(schemaEcoleCreation),
    defaultValues: { name: '', address: '', phone: '', receipt_header: '' },
  })

  const estSuperAdmin = utilisateur?.role === 'super_admin'

  async function soumettre(valeurs) {
    try {
      await creation.mutateAsync({
        name: valeurs.name.trim(),
        address: valeurs.address?.trim() || null,
        phone: valeurs.phone?.trim() || null,
        receipt_header: valeurs.receipt_header?.trim() || null,
        logo_url: null,
      })
      notify('success', 'École créée.')
      formulaire.reset()
      setOuvert(false)
      setPage(1)
    } catch (erreur) {
      notify('error', messageErreur(erreur, "Impossible de créer l'école."))
    }
  }

  if (!estSuperAdmin) {
    return (
      <div className="space-y-4">
        <PageHeader title="Écoles" subtitle="Gestion des établissements." />
        <Card>
          <EmptyState
            icon={SchoolIcon}
            title="Accès réservé"
            description="Seul le super-administrateur peut gérer les écoles."
          />
        </Card>
      </div>
    )
  }

  const items = requete.data?.items ?? []
  const total = requete.data?.total ?? 0

  return (
    <div className="space-y-4">
      <PageHeader
        title="Écoles"
        subtitle="Créez et consultez les établissements de la plateforme."
        actions={
          <Button icon={PlusIcon} onClick={() => setOuvert(true)}>
            Nouvelle école
          </Button>
        }
      />

      <Card>
        {requete.isLoading ? <Skeleton lignes={6} /> : null}
        {requete.isError ? (
          <p role="alert" className="text-sm text-danger">
            {messageErreur(requete.error, 'Impossible de charger les écoles.')}
          </p>
        ) : null}
        {!requete.isLoading && !requete.isError && items.length === 0 ? (
          <EmptyState
            icon={SchoolIcon}
            title="Aucune école"
            description="Créez la première école pour commencer."
            action={
              <Button icon={PlusIcon} onClick={() => setOuvert(true)}>
                Créer une école
              </Button>
            }
          />
        ) : null}
        {!requete.isLoading && !requete.isError && items.length > 0 ? (
          <>
            <Table columns={COLONNES} rows={items} getKey={(ligne) => ligne.id} caption="Liste des écoles" />
            <Pagination page={page} pageSize={PAGE_SIZE} total={total} onChange={setPage} />
          </>
        ) : null}
      </Card>

      <Modal
        open={ouvert}
        onClose={() => setOuvert(false)}
        title="Nouvelle école"
        footer={
          <>
            <Button variant="secondary" onClick={() => setOuvert(false)}>
              Annuler
            </Button>
            <Button type="submit" form="form-ecole" loading={creation.isPending}>
              Créer l’école
            </Button>
          </>
        }
      >
        <form id="form-ecole" className="space-y-4" onSubmit={formulaire.handleSubmit(soumettre)} noValidate>
          <FormField label="Nom de l’école" htmlFor="ecole-name" error={formulaire.formState.errors.name?.message}>
            <Input
              id="ecole-name"
              autoComplete="organization"
              invalid={Boolean(formulaire.formState.errors.name)}
              {...formulaire.register('name')}
            />
          </FormField>
          <FormField label="Téléphone" htmlFor="ecole-phone" error={formulaire.formState.errors.phone?.message}>
            <Input id="ecole-phone" autoComplete="tel" {...formulaire.register('phone')} />
          </FormField>
          <FormField label="Adresse" htmlFor="ecole-address" error={formulaire.formState.errors.address?.message}>
            <Input id="ecole-address" autoComplete="street-address" {...formulaire.register('address')} />
          </FormField>
          <FormField
            label="En-tête de reçu"
            htmlFor="ecole-header"
            hint="Texte affiché sur les reçus (facultatif)."
            error={formulaire.formState.errors.receipt_header?.message}
          >
            <Textarea id="ecole-header" rows={3} {...formulaire.register('receipt_header')} />
          </FormField>
        </form>
      </Modal>
    </div>
  )
}
