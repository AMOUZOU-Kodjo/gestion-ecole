import { FormField } from './FormField.jsx'

/**
 * Téléphone : la saisie reste libre, la validation métier est côté API.
 * @param {{value: string, onChange: (valeur: string) => void, label?: string, error?: string, hint?: string} & Omit<React.InputHTMLAttributes<HTMLInputElement>, 'value'|'onChange'>} props
 */
export function PhoneInput({ value, onChange, label, error, hint, id, ...props }) {
  const champ = (
    <div className="flex min-h-11 items-stretch overflow-hidden rounded-field border border-border bg-surface">
      <span className="flex items-center border-r border-border px-3 text-base font-semibold text-text-muted">
        +228
      </span>
      <input
        {...props}
        id={id}
        type="tel"
        inputMode="tel"
        autoComplete="tel"
        value={value || ''}
        onChange={(evenement) => onChange(evenement.target.value)}
        className={`min-h-11 flex-1 bg-transparent px-3 text-base text-text outline-none ${error ? 'text-danger' : ''} ${props.className || ''}`}
      />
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
