import { useState } from 'react'
import { useAuth } from '../../../app/auth-context.js'
import { useToast } from '../../../app/toast-context.js'
import { Button } from '../../../components/ui/Button.jsx'
import { Card } from '../../../components/ui/Card.jsx'
import { EmptyState } from '../../../components/ui/EmptyState.jsx'
import { ErrorState } from '../../../components/ui/ErrorState.jsx'
import { Modal } from '../../../components/ui/Modal.jsx'
import { PageHeader } from '../../../components/ui/PageHeader.jsx'
import { Pagination } from '../../../components/ui/Pagination.jsx'
import { SearchInput } from '../../../components/ui/SearchInput.jsx'
import { Skeleton } from '../../../components/ui/Skeleton.jsx'
import { DownloadIcon, PlusIcon, StudentsIcon } from '../../../components/ui/icons.js'
import { useDebounce } from '../../../hooks/useDebounce.js'
import { useDisclosure } from '../../../hooks/useDisclosure.js'
import { messageErreur } from '../../../lib/api/erreur.js'
import { peut } from '../../../lib/permissions.js'
import { AccountCredentialsModal } from '../components/AccountCredentialsModal.jsx'
import { StudentForm } from '../components/StudentForm.jsx'
import { StudentImportModal } from '../components/StudentImportModal.jsx'
import { StudentsTable } from '../components/StudentsTable.jsx'
import { useCreerEleve, useEleves, useImporterEleves, useRechercheEleves } from '../hooks.js'

const PAGE_SIZE = 20

/** @returns {JSX.Element} */
export function StudentsPage() {
  const { utilisateur } = useAuth()
  const { notify } = useToast()
  const creation = useDisclosure(false)
  const importModal = useDisclosure(false)
  const [recherche, setRecherche] = useState('')
  const [page, setPage] = useState(1)
  const [rapportImport, setRapportImport] = useState(null)
  const [comptesGeneres, setComptesGeneres] = useState([])

  const rechercheDifferee = useDebounce(recherche, 350).trim()
  const modeRecherche = rechercheDifferee.length >= 2
  const liste = useEleves({ page, page_size: PAGE_SIZE })
  const rechercheResultat = useRechercheEleves(rechercheDifferee, modeRecherche)

  const creer = useCreerEleve()
  const importer = useImporterEleves()

  const resultat = modeRecherche ? rechercheResultat : liste
  const lignes = resultat.data?.items || []
  const total = resultat.data?.total || 0

  const peutGerer = peut(utilisateur, 'manageStudents')

  const soumettreCreation = async (donnees) => {
    try {
      const eleve = await creer.mutateAsync(donnees)
      notify('success', 'Élève créé avec succès.')
      creation.fermer()
      setPage(1)
      if (eleve?.account) {
        setComptesGeneres([{ name: `${eleve.last_name} ${eleve.first_name}`, ...eleve.account }])
      }
    } catch (erreur) {
      notify('error', messageErreur(erreur))
    }
  }

  const soumettreImport = async ({ fichier, dryRun }) => {
    try {
      const rapport = await importer.mutateAsync({ fichier, dryRun })
      setRapportImport(rapport)
      if (dryRun) {
        notify(rapport.failed > 0 ? 'error' : 'success', rapport.failed > 0 ? 'La simulation a détecté des erreurs.' : 'Simulation terminée sans erreur.')
      } else {
        notify(rapport.failed > 0 ? 'error' : 'success', rapport.failed > 0 ? `Import terminé avec ${rapport.failed} erreur(s).` : `${rapport.created} élève(s) importé(s).`)
        if (rapport.failed === 0) {
          importModal.fermer()
          setRapportImport(null)
          setComptesGeneres(rapport.accounts || [])
        }
      }
    } catch (erreur) {
      notify('error', messageErreur(erreur))
    }
  }

  return (
    <div>
      <PageHeader
        title="Élèves"
        subtitle="Consultez les élèves, créez une fiche ou importez un fichier CSV ou Excel."
        actions={
          peutGerer ? (
            <>
              <Button variant="secondary" icon={DownloadIcon} onClick={() => { setRapportImport(null); importModal.ouvrir() }}>
                Importer CSV / Excel
              </Button>
              <Button icon={PlusIcon} onClick={creation.ouvrir}>
                Ajouter un élève
              </Button>
            </>
          ) : null
        }
      />

      <Card>
        <div className="mb-4 flex flex-col gap-3 sm:flex-row sm:items-center">
          <SearchInput
            value={recherche}
            onChange={(valeur) => {
              setRecherche(valeur)
              if (page !== 1) setPage(1)
            }}
            label="Rechercher un élève"
            placeholder="Nom, matricule ou téléphone du parent…"
          />
          {modeRecherche ? <p className="text-sm text-text-muted">Recherche active</p> : null}
        </div>

        {resultat.isLoading ? <Skeleton lignes={6} /> : null}

        {resultat.isError ? (
          <ErrorState message={messageErreur(resultat.error)} onRetry={() => resultat.refetch()} />
        ) : null}

        {!resultat.isLoading && !resultat.isError && lignes.length === 0 ? (
          <EmptyState
            icon={StudentsIcon}
            title={modeRecherche ? 'Aucun élève trouvé' : 'Aucun élève pour le moment'}
            description={
              modeRecherche
                ? 'Essayez un autre nom, matricule ou numéro de téléphone.'
                : "Ajoutez un élève ou importez un fichier CSV pour démarrer."
            }
            action={
              peutGerer && !modeRecherche ? (
                <Button icon={PlusIcon} onClick={creation.ouvrir}>
                  Ajouter un élève
                </Button>
              ) : null
            }
          />
        ) : null}

        {!resultat.isLoading && !resultat.isError && lignes.length > 0 ? (
          <>
            {!modeRecherche && (
              <div className="space-y-6">
                {Object.entries(
                  lignes.reduce((acc, eleve) => {
                    const niveau = eleve.level_name || 'Sans niveau'
                    const classe = eleve.classroom_name || 'Sans classe'
                    acc[niveau] = acc[niveau] || {}
                    acc[niveau][classe] = acc[niveau][classe] || []
                    acc[niveau][classe].push(eleve)
                    return acc
                  }, {}),
                ).map(([niveau, classes]) => (
                  <div key={niveau} className="space-y-3">
                    <h3 className="text-sm font-bold uppercase tracking-wide text-text-muted">{niveau}</h3>
                    {Object.entries(classes).map(([classe, items]) => (
                      <div key={`${niveau}-${classe}`} className="space-y-2">
                        <p className="text-sm font-semibold text-text">{classe} <span className="font-normal text-text-muted">({items.length})</span></p>
                        <StudentsTable rows={items} />
                      </div>
                    ))}
                  </div>
                ))}
              </div>
            )}
            {modeRecherche ? <StudentsTable rows={lignes} /> : null}
            {!modeRecherche ? <Pagination page={page} pageSize={PAGE_SIZE} total={total} onChange={setPage} /> : null}
          </>
        ) : null}
      </Card>

      <Modal
        open={creation.estOuvert}
        onClose={creation.fermer}
        title="Ajouter un élève"
        size="lg"
      >
        <StudentForm
          onSubmit={soumettreCreation}
          onCancel={creation.fermer}
          submitting={creer.isPending}
        />
      </Modal>

      <StudentImportModal
        open={importModal.estOuvert}
        onClose={() => {
          importModal.fermer()
          setRapportImport(null)
        }}
        onSubmit={soumettreImport}
        loading={importer.isPending}
        rapport={rapportImport}
      />

      <AccountCredentialsModal
        open={comptesGeneres.length > 0}
        onClose={() => setComptesGeneres([])}
        accounts={comptesGeneres}
      />
    </div>
  )
}
