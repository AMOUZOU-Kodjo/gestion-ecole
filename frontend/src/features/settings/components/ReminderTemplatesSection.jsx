import { useState } from 'react'
import { useToast } from '../../../app/toast-context.js'
import { Button } from '../../../components/ui/Button.jsx'
import { Card } from '../../../components/ui/Card.jsx'
import { ConfirmDialog } from '../../../components/ui/ConfirmDialog.jsx'
import { EmptyState } from '../../../components/ui/EmptyState.jsx'
import { Skeleton } from '../../../components/ui/Skeleton.jsx'
import { StatusBadge } from '../../../components/ui/StatusBadge.jsx'
import { Table } from '../../../components/ui/Table.jsx'
import { ArchiveIcon, EditIcon, MessageIcon, PlusIcon } from '../../../components/ui/icons.js'
import { messageErreur } from '../../../lib/api/erreur.js'
import { useArchiveReminderTemplate, useReminderTemplates } from '../../../hooks/useReminderTemplates.js'
import { ReminderTemplateFormModal } from './ReminderTemplateFormModal.jsx'

function apercu(texte) {
  if (!texte) return '—'
  return texte.length > 90 ? `${texte.slice(0, 90)}…` : texte
}

/** Gestion des modèles de messages de relance. */
export function ReminderTemplatesSection() {
  const { notify } = useToast()
  const [creationOuverte, setCreationOuverte] = useState(false)
  const [edition, setEdition] = useState(null)
  const [aArchiver, setAArchiver] = useState(null)

  const requete = useReminderTemplates(true)
  const archivage = useArchiveReminderTemplate()

  async function confirmerArchivage() {
    if (!aArchiver) return
    try {
      await archivage.mutateAsync(aArchiver.id)
      notify('success', `Le modèle « ${aArchiver.name} » a été archivé.`)
      setAArchiver(null)
    } catch (erreur) {
      notify('error', messageErreur(erreur, "Impossible d'archiver ce modèle."))
    }
  }

  const colonnes = [
    { key: 'name', header: 'Nom', render: (ligne) => <span className="font-semibold text-text">{ligne.name}</span> },
    { key: 'body', header: 'Message', render: (ligne) => <span className="text-text-muted">{apercu(ligne.body)}</span> },
    {
      key: 'archived_at',
      header: 'Statut',
      render: (ligne) => <StatusBadge status={ligne.archived_at ? 'archived' : 'active'} label={ligne.archived_at ? 'Archivé' : 'Actif'} />,
    },
    {
      key: 'actions',
      header: 'Actions',
      align: 'right',
      render: (ligne) => (
        <div className="flex justify-end gap-2">
          <Button variant="secondary" size="sm" icon={EditIcon} onClick={() => setEdition(ligne)}>
            Modifier
          </Button>
          <Button
            variant="ghost"
            size="sm"
            icon={ArchiveIcon}
            disabled={Boolean(ligne.archived_at)}
            onClick={() => setAArchiver(ligne)}
          >
            Archiver
          </Button>
        </div>
      ),
    },
  ]

  const items = requete.data?.items ?? []

  return (
    <Card
      title="Modèles de messages"
      actions={
        <Button icon={PlusIcon} onClick={() => setCreationOuverte(true)}>
          Nouveau modèle
        </Button>
      }
    >
      <p className="mb-4 text-sm text-text-muted">
        Ces modèles servent à préparer les relances WhatsApp. L’archivage les retire de la liste active sans supprimer
        l’historique.
      </p>
      {requete.isLoading ? <Skeleton lignes={5} /> : null}
      {requete.isError ? (
        <p role="alert" className="text-sm text-danger">
          {messageErreur(requete.error, 'Impossible de charger les modèles de messages.')}
        </p>
      ) : null}
      {!requete.isLoading && !requete.isError && items.length === 0 ? (
        <EmptyState
          icon={MessageIcon}
          title="Aucun modèle"
          description="Créez un modèle pour gagner du temps lors des relances."
          action={
            <Button icon={PlusIcon} onClick={() => setCreationOuverte(true)}>
              Créer un modèle
            </Button>
          }
        />
      ) : null}
      {!requete.isLoading && !requete.isError && items.length > 0 ? (
        <Table columns={colonnes} rows={items} getKey={(ligne) => ligne.id} caption="Modèles de messages de relance" />
      ) : null}

      <ReminderTemplateFormModal open={creationOuverte} onClose={() => setCreationOuverte(false)} modele={null} />
      <ReminderTemplateFormModal open={Boolean(edition)} onClose={() => setEdition(null)} modele={edition} />

      <ConfirmDialog
        open={Boolean(aArchiver)}
        onClose={() => setAArchiver(null)}
        onConfirm={confirmerArchivage}
        loading={archivage.isPending}
        title="Archiver ce modèle ?"
        confirmLabel="Archiver"
        message={
          aArchiver ? (
            <p>
              Le modèle <span className="font-semibold">{aArchiver.name}</span> sera archivé. Il ne sera plus proposé
              lors des relances.
            </p>
          ) : null
        }
      />
    </Card>
  )
}
