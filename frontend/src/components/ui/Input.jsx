/** @param {React.InputHTMLAttributes<HTMLInputElement> & {invalid?: boolean}} props */
export function Input({ invalid = false, className = '', ...props }) {
  return (
    <input
      className={`input min-h-11 w-full border bg-surface text-base text-text placeholder:text-text-muted ${invalid ? 'border-danger' : 'border-border'} ${className}`}
      {...props}
    />
  )
}
