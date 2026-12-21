import { useState } from 'react'
import { useToast } from '../../../app/toast-context.js'
import { useAuth } from '../../../app/auth-context.js'
import { Button } from '../../../components/ui/Button.jsx'
import { Card } from '../../../components/ui/Card.jsx'
import { ConfirmDialog } from '../../../components/ui/ConfirmDialog.jsx'
import { EmptyState } from '../../../components/ui/EmptyState.jsx'
import { Pagination } from '../../../components/ui/Pagination.jsx'
import { Skeleton } from '../../../components/ui/Skeleton.jsx'
import { StatusBadge } from '../../../components/ui/StatusBadge.jsx'
import { Table } from '../../../components/ui/Table.jsx'
import { ArchiveIcon, EditIcon, PlusIcon, UserIcon } from '../../../components/ui/icons.js'
import { messageErreur } from '../../../lib/api/erreur.js'
import { useDesactiverUtilisateur, useUtilisateurs } from '../hooks.js'
import { ROLES_UTILISATEUR } from '../schemas.js'
import { UserFormModal } from './UserFormModal.jsx'

const PAGE_SIZE = 20

const LIBELLES_ROLE = Object.fromEntries(ROLES_UTILISATEUR.map((role) => [role.value, role.label]))
LIBELLES_ROLE.super_admin = 'Super-administrateur'

/** Gestion des comptes utilisateurs de l'école. */
export function UsersSection() {
  const { utilisateur: moi } = useAuth()
  const { notify } = useToast()
  const [page, setPage] = useState(1)
  const [edition, setEdition] = useState(null)
  const [creationOuverte, setCreationOuverte] = useState(false)
  const [aDesactiver, setADesactiver] = useState(null)

  const requete = useUtilisateurs({ page, page_size: PAGE_SIZE })
  const desactivation = useDesactiverUtilisateur()

  async function confirmerDesactivation() {
    if (!aDesactiver) return
    try {
      await desactivation.mutateAsync(aDesactiver.id)
      notify('success', `Le compte de ${aDesactiver.full_name} a été désactivé.`)
      setADesactiver(null)
    } catch (erreur) {
      notify('error', messageErreur(erreur, "Impossible de désactiver cet utilisateur."))
    }
  }

  const colonnes = [
    {
      key: 'full_name',
      header: 'Nom',
      render: (ligne) => (
        <div>
          <p className="font-semibold text-text">{ligne.full_name}</p>
          <p className="text-xs text-text-muted">{ligne.email || ligne.phone || '—'}</p>
        </div>
      ),
    },
    {
      key: 'role',
      header: 'Rôle',
      render: (ligne) => LIBELLES_ROLE[ligne.role] || ligne.role,
    },
    {
      key: 'is_active',
      header: 'Statut',
      render: (ligne) => <StatusBadge status={ligne.is_active ? 'active' : 'archived'} label={ligne.is_active ? 'Actif' : 'Inactif'} />,
    },
    {
      key: 'actions',
      header: 'Actions',
      align: 'right',
      render: (ligne) => (
        <div className="flex justify-end gap-2">
          <Button
            variant="secondary"
            size="sm"
            icon={EditIcon}
            onClick={() => setEdition(ligne)}
            aria-label={`Modifier ${ligne.full_name}`}
          >
            Modifier
          </Button>
          <Button
            variant="ghost"
            size="sm"
            icon={ArchiveIcon}
            disabled={!ligne.is_active || ligne.id === moi?.id}
            onClick={() => setADesactiver(ligne)}
            aria-label={`Désactiver ${ligne.full_name}`}
          >
            Désactiver
          </Button>
        </div>
      ),
    },
  ]

  const items = requete.data?.items ?? []
  const total = requete.data?.total ?? 0

  return (
    <Card
      title="Utilisateurs"
      actions={
        <Button icon={PlusIcon} onClick={() => setCreationOuverte(true)}>
          Nouvel utilisateur
        </Button>
      }
    >
      {requete.isLoading ? <Skeleton lignes={6} /> : null}
      {requete.isError ? (
        <p role="alert" className="text-sm text-danger">
          {messageErreur(requete.error, 'Impossible de charger les utilisateurs.')}
        </p>
      ) : null}
      {!requete.isLoading && !requete.isError && items.length === 0 ? (
        <EmptyState
          icon={UserIcon}
          title="Aucun utilisateur"
          description="Ajoutez les comptes du personnel pour leur donner accès à la plateforme."
          action={
            <Button icon={PlusIcon} onClick={() => setCreationOuverte(true)}>
              Ajouter un utilisateur
            </Button>
          }
        />
      ) : null}
      {!requete.isLoading && !requete.isError && items.length > 0 ? (
        <>
          <Table columns={colonnes} rows={items} getKey={(ligne) => ligne.id} caption="Liste des utilisateurs" />
          <Pagination page={page} pageSize={PAGE_SIZE} total={total} onChange={setPage} />
        </>
      ) : null}

      <UserFormModal open={creationOuverte} onClose={() => setCreationOuverte(false)} utilisateur={null} />
      <UserFormModal open={Boolean(edition)} onClose={() => setEdition(null)} utilisateur={edition} />

      <ConfirmDialog
        open={Boolean(aDesactiver)}
        onClose={() => setADesactiver(null)}
        onConfirm={confirmerDesactivation}
        loading={desactivation.isPending}
        title="Désactiver cet utilisateur ?"
        confirmLabel="Désactiver"
        message={
          aDesactiver ? (
            <p>
              Le compte de <span className="font-semibold">{aDesactiver.full_name}</span> sera désactivé. Il ne pourra
              plus se connecter, mais l’historique reste conservé.
            </p>
          ) : null
        }
      />
    </Card>
  )
}
