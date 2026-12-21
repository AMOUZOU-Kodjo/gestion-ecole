import { useState } from 'react'
import { Button } from '../../../components/ui/Button.jsx'
import { Card } from '../../../components/ui/Card.jsx'
import { Input } from '../../../components/ui/Input.jsx'
import { PageHeader } from '../../../components/ui/PageHeader.jsx'
import { Select } from '../../../components/ui/Select.jsx'
import { DownloadIcon, ReportsIcon } from '../../../components/ui/icons.js'
import { useToast } from '../../../app/toast-context.js'
import { messageErreur } from '../../../lib/api/erreur.js'
import { telechargerEncaissements, telechargerImpayes } from '../../../lib/api/exports.js'
import { useAnnees, useClasses, useNiveaux } from '../../../hooks/useReferenceData.js'

/** Page des exports (encaissements et impayés). */
export function ReportsPage() {
  const { notify } = useToast()
  const [chargement, setChargement] = useState('')
  const [filtres, setFiltres] = useState({
    academic_year_id: '',
    classroom_id: '',
    level_id: '',
    min_days_late: '',
    min_amount: '',
    max_amount: '',
  })

  const annees = useAnnees()
  const niveaux = useNiveaux()
  const classes = useClasses(filtres.academic_year_id || undefined)

  const changer = (nom, valeur) => {
    setFiltres((prev) => {
      const suivant = { ...prev, [nom]: valeur }
      if (nom === 'academic_year_id') suivant.classroom_id = ''
      return suivant
    })
  }

  const paramsImpayes = () => {
    const params = {}
    if (filtres.academic_year_id) params.academic_year_id = filtres.academic_year_id
    if (filtres.classroom_id) params.classroom_id = filtres.classroom_id
    if (filtres.level_id) params.level_id = filtres.level_id
    if (filtres.min_days_late !== '') params.min_days_late = Number(filtres.min_days_late)
    if (filtres.min_amount !== '') params.min_amount = Number(filtres.min_amount)
    if (filtres.max_amount !== '') params.max_amount = Number(filtres.max_amount)
    return params
  }

  const exporterEncaissements = async (format) => {
    const cle = `payments-${format}`
    setChargement(cle)
    try {
      await telechargerEncaissements(format)
      notify('success', `Export des encaissements (${format.toUpperCase()}) lancé.`)
    } catch (erreur) {
      notify('error', messageErreur(erreur, "Impossible d'exporter les encaissements."))
    } finally {
      setChargement('')
    }
  }

  const exporterImpayes = async (format) => {
    const cle = `overdue-${format}`
    setChargement(cle)
    try {
      await telechargerImpayes(format, paramsImpayes())
      notify('success', `Export des impayés (${format.toUpperCase()}) lancé.`)
    } catch (erreur) {
      notify('error', messageErreur(erreur, "Impossible d'exporter les impayés."))
    } finally {
      setChargement('')
    }
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="Rapports et exports"
        subtitle="Téléchargez les journaux d'encaissements et les états d'impayés pour le suivi et l'archivage."
      />

      <Card title="Encaissements">
        <div className="space-y-4">
          <p className="text-sm text-text-muted">
            Exporte le journal des encaissements de l&apos;école au format choisi. Le fichier est généré par le serveur.
          </p>
          <div className="flex flex-wrap gap-2">
            <Button variant="secondary" icon={DownloadIcon} loading={chargement === 'payments-csv'} onClick={() => exporterEncaissements('csv')}>
              Export CSV
            </Button>
            <Button variant="secondary" icon={DownloadIcon} loading={chargement === 'payments-xlsx'} onClick={() => exporterEncaissements('xlsx')}>
              Export XLSX
            </Button>
            <Button variant="secondary" icon={DownloadIcon} loading={chargement === 'payments-pdf'} onClick={() => exporterEncaissements('pdf')}>
              Export PDF
            </Button>
          </div>
        </div>
      </Card>

      <Card title="Impayés">
        <div className="space-y-4">
          <p className="text-sm text-text-muted">
            Exporte l&apos;état des impayés avec les mêmes filtres que la liste. Les montants et soldes proviennent du serveur.
          </p>
          <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
            <Select
              aria-label="Année scolaire"
              value={filtres.academic_year_id}
              onChange={(e) => changer('academic_year_id', e.target.value)}
              placeholder="Toutes les années"
              options={(annees.data?.items ?? []).map((a) => ({ value: a.id, label: a.label }))}
            />
            <Select
              aria-label="Niveau"
              value={filtres.level_id}
              onChange={(e) => changer('level_id', e.target.value)}
              placeholder="Tous les niveaux"
              options={(niveaux.data?.items ?? []).map((n) => ({ value: n.id, label: n.name }))}
            />
            <Select
              aria-label="Classe"
              value={filtres.classroom_id}
              onChange={(e) => changer('classroom_id', e.target.value)}
              placeholder="Toutes les classes"
              options={(classes.data?.items ?? [])
                .filter((c) => !filtres.level_id || c.level_id === filtres.level_id)
                .map((c) => ({ value: c.id, label: c.name }))}
            />
            <Input
              aria-label="Jours de retard minimum"
              type="number"
              min="0"
              inputMode="numeric"
              placeholder="Retard minimum (jours)"
              value={filtres.min_days_late}
              onChange={(e) => changer('min_days_late', e.target.value)}
            />
            <Input
              aria-label="Montant minimum"
              type="number"
              min="1"
              inputMode="numeric"
              placeholder="Montant minimum (FCFA)"
              value={filtres.min_amount}
              onChange={(e) => changer('min_amount', e.target.value)}
            />
            <Input
              aria-label="Montant maximum"
              type="number"
              min="1"
              inputMode="numeric"
              placeholder="Montant maximum (FCFA)"
              value={filtres.max_amount}
              onChange={(e) => changer('max_amount', e.target.value)}
            />
          </div>
          <div className="flex flex-wrap gap-2">
            <Button variant="secondary" icon={DownloadIcon} loading={chargement === 'overdue-csv'} onClick={() => exporterImpayes('csv')}>
              Export CSV
            </Button>
            <Button variant="secondary" icon={DownloadIcon} loading={chargement === 'overdue-xlsx'} onClick={() => exporterImpayes('xlsx')}>
              Export XLSX
            </Button>
            <Button variant="secondary" icon={DownloadIcon} loading={chargement === 'overdue-pdf'} onClick={() => exporterImpayes('pdf')}>
              Export PDF
            </Button>
          </div>
          <div className="rounded-field bg-primary-soft px-3 py-2 text-sm text-primary">
            <ReportsIcon size={16} strokeWidth={1.75} className="mr-2 inline" aria-hidden="true" />
            Conseil : utilisez les filtres par classe ou ancienneté pour cibler les relances avant l&apos;export.
          </div>
        </div>
      </Card>
    </div>
  )
}
