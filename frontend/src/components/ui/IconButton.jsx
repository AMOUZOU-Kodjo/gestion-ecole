/** @param {{label: string, icon: React.ComponentType<{size?:number,strokeWidth?:number}>, variant?: 'primary'|'ghost'} & React.ButtonHTMLAttributes<HTMLButtonElement>} props */
export function IconButton({ label, icon: Icon, variant = 'ghost', className = '', ...props }) {
  const couleurs = {
    primary: 'bg-primary text-surface border-primary hover:bg-primary-hover',
    ghost: 'bg-surface text-text border-border hover:bg-primary-soft',
  }
  return (
    <button
      type="button"
      aria-label={label}
      title={label}
      className={`btn btn-square min-h-11 min-w-11 ${couleurs[variant]} ${className}`}
      {...props}
    >
      <Icon size={20} strokeWidth={1.75} />
    </button>
  )
}
