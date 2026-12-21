/** @param {{lignes?: number, className?: string}} props */
export function Skeleton({ lignes = 3, className = '' }) {
  return (
    <div aria-hidden="true" className={`flex flex-col gap-2 ${className}`}>
      {Array.from({ length: lignes }, (_, index) => (
        <div key={index} className="h-4 w-full animate-pulse rounded-field bg-border" />
      ))}
    </div>
  )
}
