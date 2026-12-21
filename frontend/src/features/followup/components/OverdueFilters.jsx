import { Button } from '../../../components/ui/Button.jsx'
import { Input } from '../../../components/ui/Input.jsx'
import { Select } from '../../../components/ui/Select.jsx'
import { FilterIcon, RefreshIcon } from '../../../components/ui/icons.js'

/**
 * Filtres de la liste des impayés. Les valeurs sont transmises telles quelles à l'API.
 * @param {{
 *   valeurs: { academic_year_id: string, classroom_id: string, level_id: string, min_days_late: string, min_amount: string, max_amount: string, sort: string, order: string },
 *   onChange: (nom: string, valeur: string) => void,
 *   onReset: () => void,
 *   annees: Array<{id: string, label: string}>,
 *   classes: Array<{id: string, name: string}>,
 *   niveaux: Array<{id: string, name: string}>,
 * }} props
 */
export function OverdueFilters({ valeurs, onChange, onReset, annees, classes, niveaux }) {
  return (
    <form
      className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4"
      onSubmit={(e) => e.preventDefault()}
      aria-label="Filtres des impayés"
    >
      <Select
        aria-label="Année scolaire"
        value={valeurs.academic_year_id}
        onChange={(e) => onChange('academic_year_id', e.target.value)}
        placeholder="Toutes les années"
        options={annees.map((a) => ({ value: a.id, label: a.label }))}
      />
      <Select
        aria-label="Niveau"
        value={valeurs.level_id}
        onChange={(e) => onChange('level_id', e.target.value)}
        placeholder="Tous les niveaux"
        options={niveaux.map((n) => ({ value: n.id, label: n.name }))}
      />
      <Select
        aria-label="Classe"
        value={valeurs.classroom_id}
        onChange={(e) => onChange('classroom_id', e.target.value)}
        placeholder="Toutes les classes"
        options={classes.map((c) => ({ value: c.id, label: c.name }))}
      />
      <Select
        aria-label="Tri"
        value={valeurs.sort}
        onChange={(e) => onChange('sort', e.target.value)}
        options={[
          { value: 'days_late', label: 'Trier par retard' },
          { value: 'balance', label: 'Trier par solde' },
          { value: 'due_date', label: 'Trier par échéance' },
          { value: 'amount', label: 'Trier par montant dû' },
          { value: 'student_name', label: 'Trier par nom' },
        ]}
      />
      <Select
        aria-label="Ordre"
        value={valeurs.order}
        onChange={(e) => onChange('order', e.target.value)}
        options={[
          { value: 'desc', label: 'Décroissant' },
          { value: 'asc', label: 'Croissant' },
        ]}
      />
      <Input
        aria-label="Jours de retard minimum"
        type="number"
        min="0"
        inputMode="numeric"
        placeholder="Retard minimum (jours)"
        value={valeurs.min_days_late}
        onChange={(e) => onChange('min_days_late', e.target.value)}
      />
      <Input
        aria-label="Montant minimum"
        type="number"
        min="1"
        inputMode="numeric"
        placeholder="Montant minimum (FCFA)"
        value={valeurs.min_amount}
        onChange={(e) => onChange('min_amount', e.target.value)}
      />
      <div className="flex gap-2">
        <Input
          aria-label="Montant maximum"
          type="number"
          min="1"
          inputMode="numeric"
          placeholder="Montant maximum (FCFA)"
          value={valeurs.max_amount}
          onChange={(e) => onChange('max_amount', e.target.value)}
        />
        <Button variant="secondary" icon={RefreshIcon} onClick={onReset} aria-label="Réinitialiser les filtres">
          <span className="sr-only sm:not-sr-only">Réinitialiser</span>
        </Button>
      </div>
      <p className="text-xs text-text-muted sm:col-span-2 xl:col-span-4 flex items-center gap-1">
        <FilterIcon size={14} strokeWidth={1.75} aria-hidden="true" />
        Les montants sont en FCFA entiers, comme renvoyés par le serveur.
      </p>
    </form>
  )
}
