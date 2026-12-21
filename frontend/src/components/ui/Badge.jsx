/** @param {{children: React.ReactNode, tone?: 'neutral'|'primary'|'success'|'warning'|'danger'|'info', className?: string}} props */
export function Badge({ children, tone = 'neutral', className = '' }) {
  const tons = {
    neutral: 'bg-bg text-text-muted border-border',
    primary: 'bg-primary-soft text-primary border-primary',
    success: 'bg-success/10 text-success border-success',
    warning: 'bg-warning/10 text-warning border-warning',
    danger: 'bg-danger/10 text-danger border-danger',
    info: 'bg-info/10 text-info border-info',
  }
  return (
    <span className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-xs font-bold ${tons[tone]} ${className}`}>
      {children}
    </span>
  )
}
