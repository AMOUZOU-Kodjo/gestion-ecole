import { useEffect, useRef } from 'react'
import { CloseIcon } from './icons.js'
import { IconButton } from './IconButton.jsx'

/** @param {{open: boolean, onClose: () => void, title: string, children: React.ReactNode, footer?: React.ReactNode, size?: 'md'|'lg'}} props */
export function Modal({ open, onClose, title, children, footer, size = 'md' }) {
  const panneau = useRef(null)

  useEffect(() => {
    if (!open) return undefined
    const precedente = document.activeElement
    const ancienOverflow = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    panneau.current?.querySelector('input, select, textarea, button')?.focus()

    const surTouche = (evenement) => {
      if (evenement.key === 'Escape') onClose()
    }
    document.addEventListener('keydown', surTouche)
    return () => {
      document.removeEventListener('keydown', surTouche)
      document.body.style.overflow = ancienOverflow
      if (precedente instanceof HTMLElement) precedente.focus()
    }
  }, [open, onClose])

  if (!open) return null

  return (
    <div className="fixed inset-0 z-50 flex items-end justify-center bg-text/50 p-0 sm:items-center sm:p-4">
      <button
        type="button"
        aria-label="Fermer la fenêtre"
        className="absolute inset-0 cursor-default"
        onClick={onClose}
      />
      <div
        ref={panneau}
        role="dialog"
        aria-modal="true"
        aria-label={title}
        className={`relative z-10 max-h-[90vh] w-full overflow-y-auto rounded-t-box border border-border bg-surface shadow-xl sm:rounded-box ${size === 'lg' ? 'sm:max-w-4xl' : 'sm:max-w-xl'}`}
      >
        <header className="sticky top-0 flex items-center justify-between gap-3 border-b border-border bg-surface px-4 py-3 sm:px-6">
          <h2 className="text-lg font-bold text-text">{title}</h2>
          <IconButton label="Fermer" icon={CloseIcon} onClick={onClose} />
        </header>
        <div className="px-4 py-4 sm:px-6 sm:py-5">{children}</div>
        {footer ? (
          <footer className="sticky bottom-0 flex flex-wrap justify-end gap-2 border-t border-border bg-surface px-4 py-3 sm:px-6">
            {footer}
          </footer>
        ) : null}
      </div>
    </div>
  )
}
