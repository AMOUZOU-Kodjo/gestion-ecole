/** @param {{label: string, htmlFor?: string, error?: string, hint?: string, children: React.ReactNode}} props */
export function FormField({ label, htmlFor, error, hint, children }) {
  return (
    <div className="flex flex-col gap-1">
      <label htmlFor={htmlFor} className="text-sm font-semibold text-text">
        {label}
      </label>
      {children}
      {hint ? <p className="text-sm text-text-muted">{hint}</p> : null}
      {error ? (
        <p role="alert" className="text-sm font-medium text-danger">
          {error}
        </p>
      ) : null}
    </div>
  )
}
