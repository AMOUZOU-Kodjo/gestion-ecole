import { createContext, useContext } from 'react'

export const AuthContext = createContext(null)

/** @returns {{utilisateur: object|null, statut: 'loading'|'authenticated'|'anonymous', connecter: (identifiant: string, motDePasse: string) => Promise<void>, connecterDemoInstantanee: () => Promise<void>, deconnecter: () => Promise<void>}} */
export function useAuth() {
  const contexte = useContext(AuthContext)
  if (!contexte) throw new Error('useAuth doit être utilisé dans AuthProvider')
  return contexte
}
