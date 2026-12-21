import { FormField } from './FormField.jsx'

/**
 * Montant entier en FCFA. La valeur reste un nombre pour l'API ; l'affichage
 * est formaté avec des espaces insécables fines, sans décimale.
 * @param {{value: number|string|null, onChange: (valeur: number|null) => void, label?: string, error?: string, hint?: string} & Omit<React.InputHTMLAttributes<HTMLInputElement>, 'value'|'onChange'>} props
 */
export function MoneyInput({ value, onChange, label, error, hint, id, ...props }) {
  const texte =
    value === null || value === undefined || value === '' ? '' : new Intl.NumberFormat('fr-FR').format(Number(value))

  const champ = (
    <div className="relative">
      <input
        {...props}
        id={id}
        type="text"
        inputMode="numeric"
        autoComplete="off"
        value={texte}
        onChange={(evenement) => {
          const chiffres = evenement.target.value.replace(/\D/g, '')
          onChange(chiffres === '' ? null : Number(chiffres))
        }}
        className={`input min-h-11 w-full border bg-surface pr-16 text-base tabular-nums text-text ${error ? 'border-danger' : 'border-border'} ${props.className || ''}`}
      />
      <span className="pointer-events-none absolute inset-y-0 right-4 flex items-center text-sm font-semibold text-text-muted">
        FCFA
      </span>
    </div>
  )

  return label ? (
    <FormField label={label} htmlFor={id} error={error} hint={hint}>
      {champ}
    </FormField>
  ) : (
    champ
  )
}
