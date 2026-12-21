import { useMediaQuery } from '../../hooks/useMediaQuery.js'
import { Table } from './Table.jsx'

/**
 * Tableau sur écran large, cartes sur téléphone. `renderCard` reçoit la ligne
 * et rend le contenu de la carte ; les mêmes données sont donc conservées.
 * @param {{columns: object[], rows: object[], getKey?: (ligne: object, index: number) => string, renderCard: (ligne: object) => React.ReactNode, caption?: string}} props
 */
export function ResponsiveTable({ columns, rows, getKey, renderCard, caption }) {
  const grandEcran = useMediaQuery('(min-width: 768px)')
  if (grandEcran) return <Table columns={columns} rows={rows} getKey={getKey} caption={caption} />

  return (
    <div className="flex flex-col gap-3">
      {rows.map((ligne, index) => (
        <article
          key={getKey ? getKey(ligne, index) : index}
          className="rounded-box border border-border bg-surface p-4"
        >
          {renderCard(ligne)}
        </article>
      ))}
    </div>
  )
}
