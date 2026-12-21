/** @param {{title: string, subtitle?: string, actions?: React.ReactNode, backTo?: string, onBack?: () => void}} props */
export function PageHeader({ title, subtitle, actions, backTo, onBack }) {
  return (
    <header className="mb-5 flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
      <div className="min-w-0">
        {backTo || onBack ? (
          <button type="button" onClick={onBack} className="mb-1 text-sm font-semibold text-primary underline">
            {backTo || 'Retour'}
          </button>
        ) : null}
        <h1 className="text-2xl font-bold text-text sm:text-3xl">{title}</h1>
        {subtitle ? <p className="mt-1 text-sm text-text-muted sm:text-base">{subtitle}</p> : null}
      </div>
      {actions ? <div className="flex flex-wrap gap-2">{actions}</div> : null}
    </header>
  )
}
