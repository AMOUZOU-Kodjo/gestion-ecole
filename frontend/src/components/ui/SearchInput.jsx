import { CloseIcon, SearchIcon } from './icons.js'
import { Input } from './Input.jsx'

/** @param {{value: string, onChange: (valeur: string) => void, label?: string, placeholder?: string}} props */
export function SearchInput({ value, onChange, label = 'Rechercher', placeholder = 'Rechercher…', ...props }) {
  return (
    <div className="relative flex-1">
      <label htmlFor="recherche" className="sr-only">
        {label}
      </label>
      <SearchIcon
        size={20}
        strokeWidth={1.75}
        aria-hidden="true"
        className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-text-muted"
      />
      <Input
        {...props}
        id="recherche"
        type="search"
        value={value}
        placeholder={placeholder}
        onChange={(evenement) => onChange(evenement.target.value)}
        className="pl-11 pr-11"
      />
      {value ? (
        <button
          type="button"
          aria-label="Effacer la recherche"
          onClick={() => onChange('')}
          className="btn btn-square btn-sm absolute right-1 top-1/2 min-h-9 min-w-9 -translate-y-1/2 border-transparent text-text-muted"
        >
          <CloseIcon size={18} strokeWidth={1.75} />
        </button>
      ) : null}
    </div>
  )
}
