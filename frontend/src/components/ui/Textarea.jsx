/** @param {React.TextareaHTMLAttributes<HTMLTextAreaElement>} props */
export function Textarea({ className = '', rows = 4, ...props }) {
  return (
    <textarea
      rows={rows}
      className={`textarea w-full border border-border bg-surface text-base text-text placeholder:text-text-muted ${className}`}
      {...props}
    />
  )
}
