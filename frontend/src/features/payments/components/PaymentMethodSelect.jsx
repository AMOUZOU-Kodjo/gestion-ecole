import { Select } from '../../../components/ui/Select.jsx'
import { FormField } from '../../../components/ui/FormField.jsx'
import { METHODES_PAIEMENT } from '../schemas.js'

/**
 * @param {{value: string, onChange: (valeur: string) => void, error?: string, id?: string}} props
 */
export function PaymentMethodSelect({ value, onChange, error, id = 'method' }) {
  return (
    <FormField label="Moyen de paiement" htmlFor={id} error={error}>
      <Select
        id={id}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder="Choisir un moyen"
        options={METHODES_PAIEMENT}
        aria-invalid={Boolean(error)}
      />
    </FormField>
  )
}
