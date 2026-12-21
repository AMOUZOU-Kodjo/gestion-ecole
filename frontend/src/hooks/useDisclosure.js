import { useCallback, useState } from 'react'

/** État ouvert/fermé réutilisable (menu mobile, modales). */
export function useDisclosure(ouvertAuDepart = false) {
  const [estOuvert, setEstOuvert] = useState(ouvertAuDepart)
  const ouvrir = useCallback(() => setEstOuvert(true), [])
  const fermer = useCallback(() => setEstOuvert(false), [])
  const basculer = useCallback(() => setEstOuvert((valeur) => !valeur), [])
  return { estOuvert, ouvrir, fermer, basculer }
}
