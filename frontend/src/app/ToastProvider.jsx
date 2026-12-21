import { useCallback, useMemo, useState } from 'react'
import { Toast } from '../components/ui/Toast.jsx'
import { ToastContext } from './toast-context.js'

/** @param {{children: React.ReactNode}} props */
export function ToastProvider({ children }) {
  const [toasts, setToasts] = useState([])

  const fermer = useCallback((id) => {
    setToasts((liste) => liste.filter((toast) => toast.id !== id))
  }, [])

  const notify = useCallback(
    (type, message) => {
      const id = typeof crypto !== 'undefined' && crypto.randomUUID ? crypto.randomUUID() : String(Date.now())
      setToasts((liste) => [...liste, { id, type, message }])
      setTimeout(() => fermer(id), type === 'error' ? 8000 : 5000)
    },
    [fermer],
  )

  const valeur = useMemo(() => ({ toasts, notify, fermer }), [toasts, notify, fermer])

  return (
    <ToastContext.Provider value={valeur}>
      {children}
      <div className="pointer-events-none fixed inset-x-0 bottom-0 z-[60] flex flex-col gap-2 p-3 sm:inset-x-auto sm:right-0 sm:w-96">
        {toasts.map((toast) => (
          <Toast key={toast.id} {...toast} onClose={fermer} />
        ))}
      </div>
    </ToastContext.Provider>
  )
}
