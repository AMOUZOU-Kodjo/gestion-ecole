import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useDisclosure } from '../hooks/useDisclosure.js'
import { PageHeader } from '../components/layout/PageHeader.jsx'
import { Button } from '../components/ui/Button.jsx'
import { IconButton } from '../components/ui/IconButton.jsx'
import { Input } from '../components/ui/Input.jsx'
import { Select } from '../components/ui/Select.jsx'
import { Textarea } from '../components/ui/Textarea.jsx'
import { FormField } from '../components/ui/FormField.jsx'
import { MoneyInput } from '../components/ui/MoneyInput.jsx'
import { PhoneInput } from '../components/ui/PhoneInput.jsx'
import { Card } from '../components/ui/Card.jsx'
import { Badge } from '../components/ui/Badge.jsx'
import { StatusBadge } from '../components/ui/StatusBadge.jsx'
import { Table } from '../components/ui/Table.jsx'
import { ResponsiveTable } from '../components/ui/ResponsiveTable.jsx'
import { Pagination } from '../components/ui/Pagination.jsx'
import { SearchInput } from '../components/ui/SearchInput.jsx'
import { Modal } from '../components/ui/Modal.jsx'
import { ConfirmDialog } from '../components/ui/ConfirmDialog.jsx'
import { Toast } from '../components/ui/Toast.jsx'
import { Spinner } from '../components/ui/Spinner.jsx'
import { Skeleton } from '../components/ui/Skeleton.jsx'
import { EmptyState } from '../components/ui/EmptyState.jsx'
import { ErrorState } from '../components/ui/ErrorState.jsx'
import { StatCard } from '../components/ui/StatCard.jsx'
import { SearchIcon, SchoolIcon } from '../components/ui/icons.js'

const colonnes = [
  { key: 'matricule', header: 'Matricule' },
  { key: 'nom', header: 'Élève' },
  { key: 'statut', header: 'Statut', render: (ligne) => <StatusBadge status={ligne.statutBrut} /> },
  { key: 'montant', header: 'Solde', align: 'right', render: (ligne) => <span className="tabular-nums">{ligne.montant} FCFA</span> },
]
const lignes = [
  { id: '1', matricule: '2026-0001', nom: 'Amissah K.', statutBrut: 'paid', montant: 0 },
  { id: '2', matricule: '2026-0002', nom: 'Kodjo A.', statutBrut: 'partial', montant: 25000 },
  { id: '3', matricule: '2026-0003', nom: 'Akossiwa D.', statutBrut: 'overdue', montant: 50000 },
]

/** Page de développement : toutes les briques d'interface et leurs variantes. */
export function DesignPage() {
  const modale = useDisclosure(false)
  const confirmation = useDisclosure(false)
  const [recherche, setRecherche] = useState('')
  const [montant, setMontant] = useState(50000)
  const [telephone, setTelephone] = useState('90000000')
  const [page, setPage] = useState(1)
  const [option, setOption] = useState('cash')

  return (
    <div className="mx-auto max-w-6xl p-4 sm:p-6">
      <PageHeader
        title="Design system"
        subtitle="Toutes les briques réutilisables, vérifiées à 360 px et sur ordinateur."
        actions={<Link to="/tableau-de-bord"><Button variant="secondary">Retour à l'application</Button></Link>}
      />

      <div className="flex flex-col gap-5">
        <Card title="Boutons">
          <div className="flex flex-wrap gap-2">
            <Button>Primaire</Button>
            <Button variant="secondary">Secondaire</Button>
            <Button variant="ghost">Fantôme</Button>
            <Button variant="danger">Danger</Button>
            <Button loading>Chargement</Button>
            <Button size="sm" icon={SearchIcon}>Petit</Button>
            <IconButton label="Exemple d'icône" icon={SchoolIcon} />
          </div>
        </Card>

        <Card title="Champs de saisie">
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <FormField label="Texte" htmlFor="design-texte" hint="Aide sous le champ">
              <Input id="design-texte" placeholder="Saisir…" />
            </FormField>
            <FormField label="Erreur" htmlFor="design-erreur" error="Ce champ est requis.">
              <Input id="design-erreur" invalid />
            </FormField>
            <Select
              aria-label="Moyen de paiement"
              value={option}
              onChange={(evenement) => setOption(evenement.target.value)}
              options={[
                { value: 'cash', label: 'Espèces' },
                { value: 'mobile_money', label: 'Mobile money' },
              ]}
            />
            <Textarea aria-label="Notes" placeholder="Notes…" />
            <MoneyInput label="Montant" value={montant} onChange={setMontant} />
            <PhoneInput label="Téléphone" value={telephone} onChange={setTelephone} />
            <div className="sm:col-span-2">
              <SearchInput value={recherche} onChange={setRecherche} placeholder="Rechercher un élève…" />
            </div>
          </div>
        </Card>

        <Card title="Badges et statuts">
          <div className="flex flex-wrap gap-2">
            <Badge>Neutre</Badge>
            <Badge tone="primary">Primaire</Badge>
            <Badge tone="success">Succès</Badge>
            <Badge tone="warning">Attention</Badge>
            <Badge tone="danger">Danger</Badge>
            <Badge tone="info">Info</Badge>
            {['paid', 'partial', 'unpaid', 'overdue', 'pending', 'sent', 'cancelled'].map((statut) => (
              <StatusBadge key={statut} status={statut} />
            ))}
          </div>
        </Card>

        <Card title="Cartes de statistique">
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
            <StatCard label="Encaissé" value="125 000 FCFA" icon={SchoolIcon} hint="Exemple" />
            <StatCard label="Taux" value="82,5 %" />
            <StatCard label="Impayés" value="3 dossiers" />
          </div>
        </Card>

        <Card title="Tableaux">
          <Table columns={colonnes} rows={lignes} getKey={(ligne) => ligne.id} caption="Exemple de tableau" />
          <div className="mt-6">
            <ResponsiveTable
              columns={colonnes}
              rows={lignes}
              getKey={(ligne) => ligne.id}
              renderCard={(ligne) => (
                <div className="flex items-center justify-between gap-2">
                  <div>
                    <p className="font-bold">{ligne.nom}</p>
                    <p className="text-sm text-text-muted">{ligne.matricule}</p>
                  </div>
                  <StatusBadge status={ligne.statutBrut} />
                </div>
              )}
            />
          </div>
          <Pagination page={page} pageSize={1} total={3} onChange={setPage} />
        </Card>

        <Card title="Fenêtres et confirmations">
          <div className="flex flex-wrap gap-2">
            <Button onClick={modale.ouvrir}>Ouvrir une modale</Button>
            <Button variant="secondary" onClick={confirmation.ouvrir}>Confirmer une action</Button>
          </div>
          <Modal
            open={modale.estOuvert}
            onClose={modale.fermer}
            title="Exemple de modale"
            footer={<Button onClick={modale.fermer}>Fermer</Button>}
          >
            <p className="text-text">Le contenu de la modale s'affiche ici.</p>
          </Modal>
          <ConfirmDialog
            open={confirmation.estOuvert}
            onClose={confirmation.fermer}
            onConfirm={confirmation.fermer}
            title="Confirmer ?"
            message="Toute action destructive doit passer par cette confirmation."
            confirmLabel="Confirmer"
          />
        </Card>

        <Card title="Notifications et états">
          <div className="flex flex-col gap-3">
            <Toast id="succes" type="success" message="Enregistrement réussi." onClose={() => {}} />
            <Toast id="erreur" type="error" message="Le serveur a refusé la requête." onClose={() => {}} />
            <Toast id="info" type="info" message="Information utile." onClose={() => {}} />
            <Spinner />
            <Skeleton lignes={2} />
            <EmptyState title="Aucun résultat" description="Modifiez vos filtres pour élargir la recherche." icon={SearchIcon} />
            <ErrorState onRetry={() => {}} />
          </div>
        </Card>
      </div>
    </div>
  )
}
