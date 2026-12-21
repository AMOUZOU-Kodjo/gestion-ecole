/** @param {React.SelectHTMLAttributes<HTMLSelectElement> & {options: {value: string, label: string}[], placeholder?: string}} props */
export function Select({ options, placeholder, className = '', ...props }) {
  return (
    <select
      className={`select min-h-11 w-full border border-border bg-surface text-base text-text ${className}`}
      {...props}
    >
      {placeholder ? <option value="">{placeholder}</option> : null}
      {options.map((option) => (
        <option key={option.value} value={option.value}>
          {option.label}
        </option>
      ))}
    </select>
  )
}
