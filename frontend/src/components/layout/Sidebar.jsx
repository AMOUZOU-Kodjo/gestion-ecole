import { useEffect, useRef } from 'react'
import { NavLink } from 'react-router-dom'
import { CollapseIcon, CloseIcon, ExpandIcon } from '../ui/icons.js'
import { IconButton } from '../ui/IconButton.jsx'

/**
 * @param {{
 *   ouvert: boolean, reduit: boolean, entrees: {label: string, to: string, icon: React.ComponentType<{size?:number,strokeWidth?:number}>}[],
 *   onClose: () => void, onToggleReduit: () => void, grandEcran: boolean
 * }} props
 */
export function Sidebar({ ouvert, reduit, entrees, onClose, onToggleReduit, grandEcran }) {
  const panneau = useRef(null)

  useEffect(() => {
    if (!ouvert || grandEcran) return undefined
    const elements = () =>
      Array.from(panneau.current?.querySelectorAll('a[href], button:not([disabled])') || [])
    elements()[0]?.focus()

    const surTouche = (evenement) => {
      if (evenement.key === 'Escape') {
        onClose()
        return
      }
      if (evenement.key !== 'Tab') return
      const focusables = elements()
      if (focusables.length === 0) return
      const premier = focusables[0]
      const dernier = focusables[focusables.length - 1]
      if (evenement.shiftKey && document.activeElement === premier) {
        evenement.preventDefault()
        dernier.focus()
      } else if (!evenement.shiftKey && document.activeElement === dernier) {
        evenement.preventDefault()
        premier.focus()
      }
    }
    document.addEventListener('keydown', surTouche)
    return () => document.removeEventListener('keydown', surTouche)
  }, [ouvert, grandEcran, onClose])

  return (
    <>
      {ouvert && !grandEcran ? (
        <button
          type="button"
          aria-label="Fermer le menu"
          className="fixed inset-0 z-30 bg-text/50 lg:hidden"
          onClick={onClose}
        />
      ) : null}
      <aside
        id="navigation-principale"
        ref={panneau}
        aria-label="Navigation principale"
        className={`fixed inset-y-0 left-0 z-40 flex flex-col border-r border-border bg-surface transition-transform duration-200 ${
          reduit && grandEcran ? 'lg:w-20' : 'lg:w-64'
        } w-64 ${ouvert ? 'translate-x-0' : '-translate-x-full'} ${grandEcran ? 'lg:translate-x-0' : ''}`}
      >
        <div className="flex min-h-16 items-center justify-between gap-2 border-b border-border px-3">
          {!reduit || !grandEcran ? (
            <div className="flex min-w-0 items-center gap-2">
              <img src="/logo.png" alt="Sukufe" className="h-10 w-auto max-w-[120px] shrink-0 object-contain" />
              <div className="min-w-0">
                <p className="truncate text-sm font-bold text-primary">Sukufe</p>
                <p className="truncate text-xs text-text-muted">Espace de travail</p>
              </div>
            </div>
          ) : (
            <img src="/logo.png" alt="Sukufe" className="mx-auto h-9 w-auto max-w-[44px] object-contain" />
          )}
          {grandEcran ? (
            <IconButton
              label={reduit ? 'Ouvrir le menu' : 'Réduire le menu'}
              icon={reduit ? ExpandIcon : CollapseIcon}
              onClick={onToggleReduit}
            />
          ) : (
            <IconButton label="Fermer le menu" icon={CloseIcon} onClick={onClose} />
          )}
        </div>

        <nav className="flex-1 overflow-y-auto p-2">
          <ul className="flex flex-col gap-1">
            {entrees.map((entree) => {
              const Icone = entree.icon
              return (
                <li key={entree.to}>
                  <NavLink
                    to={entree.to}
                    end={entree.to === '/'}
                    onClick={() => {
                      if (!grandEcran) onClose()
                    }}
                    title={reduit && grandEcran ? entree.label : undefined}
                    className={({ isActive }) =>
                      `flex min-h-11 items-center gap-3 rounded-field px-3 text-sm font-semibold transition-colors ${
                        isActive ? 'bg-primary-soft text-primary' : 'text-text-muted hover:bg-bg hover:text-text'
                      } ${reduit && grandEcran ? 'justify-center px-0' : ''}`
                    }
                  >
                    <Icone size={20} strokeWidth={1.75} aria-hidden="true" className="shrink-0" />
                    {!reduit || !grandEcran ? <span className="truncate">{entree.label}</span> : null}
                    {reduit && grandEcran ? <span className="sr-only">{entree.label}</span> : null}
                  </NavLink>
                </li>
              )
            })}
          </ul>
        </nav>
      </aside>
    </>
  )
}
