/**
 * @param {{
 *   columns: {key: string, header: string, align?: 'left'|'right'|'center', render?: (ligne: object) => React.ReactNode}[],
 *   rows: object[],
 *   getKey?: (ligne: object, index: number) => string,
 *   caption?: string,
 *   dense?: boolean
 * }} props
 */
export function Table({ columns, rows, getKey, caption, dense = false }) {
  const alignements = { left: 'text-left', right: 'text-right', center: 'text-center' }
  return (
    <div className="w-full overflow-x-auto">
      <table className="w-full min-w-[640px] border-collapse text-sm">
        {caption ? <caption className="sr-only">{caption}</caption> : null}
        <thead>
          <tr className="border-b border-border text-left text-xs font-bold uppercase tracking-wide text-text-muted">
            {columns.map((colonne) => (
              <th
                key={colonne.key}
                scope="col"
                className={`px-3 py-2 font-bold ${alignements[colonne.align || 'left']}`}
              >
                {colonne.header}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((ligne, index) => (
            <tr key={getKey ? getKey(ligne, index) : index} className="border-b border-border last:border-0">
              {columns.map((colonne) => (
                <td
                  key={colonne.key}
                  className={`px-3 align-middle ${dense ? 'py-2' : 'py-3'} ${alignements[colonne.align || 'left']}`}
                >
                  {colonne.render ? colonne.render(ligne) : ligne[colonne.key] ?? '—'}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
