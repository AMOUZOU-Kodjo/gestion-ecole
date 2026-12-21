/** @param {{title?: React.ReactNode, actions?: React.ReactNode, children: React.ReactNode, className?: string}} props */
export function Card({ title, actions, children, className = '' }) {
  return (
    <section className={`rounded-box border border-border bg-surface shadow-sm ${className}`}>
      {title || actions ? (
        <header className="flex flex-wrap items-center justify-between gap-3 border-b border-border px-4 py-3 sm:px-6">
          {title ? <h2 className="text-lg font-bold text-text">{title}</h2> : <span />}
          {actions ? <div className="flex flex-wrap items-center gap-2">{actions}</div> : null}
        </header>
      ) : null}
      <div className="p-4 sm:p-6">{children}</div>
    </section>
  )
}
