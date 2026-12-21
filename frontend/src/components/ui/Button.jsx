import { LoadingIcon } from './icons.js'

/** @param {{variant?: 'primary'|'secondary'|'ghost'|'danger', size?: 'sm'|'md', loading?: boolean, icon?: React.ComponentType<{size?:number,strokeWidth?:number}>, children?: React.ReactNode} & React.ButtonHTMLAttributes<HTMLButtonElement>} props */
export function Button({
  variant = 'primary',
  size = 'md',
  loading = false,
  icon: Icon,
  children,
  className = '',
  disabled,
  ...props
}) {
  const variantes = {
    primary: 'bg-primary text-surface border-primary hover:bg-primary-hover hover:border-primary-hover',
    secondary: 'bg-surface text-text border-border hover:bg-primary-soft',
    ghost: 'bg-transparent text-primary border-transparent hover:bg-primary-soft',
    danger: 'bg-danger text-surface border-danger hover:bg-danger',
  }
  const tailles = { sm: 'min-h-10 px-3 text-sm', md: 'min-h-11 px-4 text-base' }

  return (
    <button
      type="button"
      className={`btn min-h-11 gap-2 font-semibold disabled:opacity-60 ${variantes[variant]} ${tailles[size]} ${className}`}
      disabled={disabled || loading}
      {...props}
    >
      {loading ? <LoadingIcon size={20} strokeWidth={1.75} className="animate-spin" /> : null}
      {Icon && !loading ? <Icon size={20} strokeWidth={1.75} /> : null}
      {children}
    </button>
  )
}
