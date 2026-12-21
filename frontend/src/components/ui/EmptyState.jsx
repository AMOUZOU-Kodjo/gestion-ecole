/** @param {{title: string, description?: string, icon?: React.ComponentType<{size?:number,strokeWidth?:number}>, action?: React.ReactNode}} props */
export function EmptyState({ title, description, icon: Icone, action }) {
  return (
    <div className="flex flex-col items-center gap-2 rounded-box border border-dashed border-border bg-surface px-4 py-10 text-center">
      {Icone ? <Icone size={32} strokeWidth={1.75} className="text-text-muted" aria-hidden="true" /> : null}
      <h3 className="text-base font-bold text-text">{title}</h3>
      {description ? <p className="max-w-md text-sm text-text-muted">{description}</p> : null}
      {action}
    </div>
  )
}
