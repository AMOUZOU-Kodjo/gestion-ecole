import { useState } from 'react'
import { Button } from '../../../components/ui/Button.jsx'
import { FormField } from '../../../components/ui/FormField.jsx'
import { Input } from '../../../components/ui/Input.jsx'
import { Modal } from '../../../components/ui/Modal.jsx'

/**
 * @param {{
 *   open: boolean,
 *   onClose: () => void,
 *   onSubmit: (donnees: { fichier: File, dryRun: boolean }) => Promise<void> | void,
 *   loading?: boolean,
 *   rapport?: import('../../../lib/api/types.js').ImportReport | null,
 * }} props
 */
export function StudentImportModal({ open, onClose, onSubmit, loading = false, rapport = null }) {
  const [fichier, setFichier] = useState(null)
  const [dryRun, setDryRun] = useState(true)

  const fermer = () => {
    setFichier(null)
    setDryRun(true)
    onClose()
  }

  return (
    <Modal
      open={open}
      onClose={fermer}
      title="Importer des élèves (CSV ou Excel)"
      size="lg"
      footer={
        <>
          <Button variant="secondary" onClick={fermer}>
            Fermer
          </Button>
          <Button
            onClick={() => fichier && onSubmit({ fichier, dryRun })}
            loading={loading}
            disabled={!fichier}
          >
            {dryRun ? 'Vérifier le fichier' : "Lancer l'import"}
          </Button>
        </>
      }
    >
      <div className="flex flex-col gap-4">
        <p className="text-sm text-text-muted">
          Format attendu : colonnes <span className="font-semibold">last_name;first_name;birth_date;sex;classroom;status</span>.
          CSV (point-virgule, UTF-8) ou Excel <span className="font-semibold">.xlsx</span>.
        </p>

        <FormField label="Fichier (CSV ou .xlsx)" htmlFor="student-import-file" hint="L'import se fait sur l'année scolaire courante ouverte.">
          <Input
            id="student-import-file"
            type="file"
            accept=".csv,text/csv,.xlsx,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            onChange={(evenement) => setFichier(evenement.target.files?.[0] || null)}
          />
        </FormField>

        <label className="flex min-h-11 items-center gap-3 text-sm text-text">
          <input
            type="checkbox"
            checked={dryRun}
            onChange={(evenement) => setDryRun(evenement.target.checked)}
            className="h-5 w-5 rounded border-border text-primary"
          />
          <span>Simulation (ne crée rien dans la base)</span>
        </label>

        {rapport ? (
          <div className="rounded-box border border-border bg-bg p-4">
            <h3 className="text-base font-bold text-text">Rapport</h3>
            <p className="mt-1 text-sm text-text-muted">
              {rapport.dry_run ? 'Simulation' : 'Import réel'} · {rapport.total} ligne(s) · {rapport.created} créée(s) ·{' '}
              {rapport.failed} en erreur
            </p>

            {rapport.errors?.length > 0 ? (
              <div className="mt-3 overflow-x-auto">
                <table className="w-full min-w-[420px] border-collapse text-sm">
                  <thead>
                    <tr className="border-b border-border text-left text-xs font-bold uppercase tracking-wide text-text-muted">
                      <th className="px-2 py-2">Ligne</th>
                      <th className="px-2 py-2">Champ</th>
                      <th className="px-2 py-2">Message</th>
                    </tr>
                  </thead>
                  <tbody>
                    {rapport.errors.map((erreur, index) => (
                      <tr key={`${erreur.line}-${erreur.field}-${index}`} className="border-b border-border last:border-0">
                        <td className="px-2 py-2 tabular-nums">{erreur.line}</td>
                        <td className="px-2 py-2">{erreur.field}</td>
                        <td className="px-2 py-2 text-danger">{erreur.message}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <p className="mt-3 text-sm font-medium text-success">Aucune erreur détectée.</p>
            )}
          </div>
        ) : null}
      </div>
    </Modal>
  )
}
