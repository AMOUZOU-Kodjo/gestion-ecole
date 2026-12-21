import { createContext, useContext } from 'react'

export const ToastContext = createContext(null)

/** @returns {{toasts: object[], notify: (type: 'success'|'error'|'info', message: string) => void, fermer: (id: string) => void}} */
export function useToast() {
  const contexte = useContext(ToastContext)
  if (!contexte) throw new Error('useToast doit être utilisé dans ToastProvider')
  return contexte
}
