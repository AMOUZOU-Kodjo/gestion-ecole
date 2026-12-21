/**
 * Sélecteur de période pour le tableau de bord.
 * @param {{value: 'day'|'week'|'month', onChange: (valeur: 'day'|'week'|'month') => void}} props
 */
export function PeriodSelector({ value, onChange }) {
  const options = [
    { value: 'day', label: 'Jour' },
    { value: 'week', label: 'Semaine' },
    { value: 'month', label: 'Mois' },
  ]
  return (
    <div className="inline-flex rounded-field border border-border bg-surface p-1" role="radiogroup" aria-label="Période">
      {options.map((option) => {
        const actif = value === option.value
        return (
          <button
            key={option.value}
            type="button"
            role="radio"
            aria-checked={actif}
            onClick={() => onChange(option.value)}
            className={`min-h-11 rounded-field px-4 text-sm font-semibold transition-colors ${
              actif ? 'bg-primary text-surface' : 'text-text-muted hover:bg-primary-soft hover:text-text'
            }`}
          >
            {option.label}
          </button>
        )
      })}
    </div>
  )
}
