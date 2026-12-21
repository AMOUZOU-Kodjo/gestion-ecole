import { useEffect, useState } from 'react'

/** @param {string} requete */
export function useMediaQuery(requete) {
  const [correspond, setCorrespond] = useState(() =>
    typeof window !== 'undefined' && typeof window.matchMedia === 'function'
      ? window.matchMedia(requete).matches
      : false,
  )

  useEffect(() => {
    if (typeof window === 'undefined' || typeof window.matchMedia !== 'function') return undefined
    const media = window.matchMedia(requete)
    const mettreAJour = (evenement) => setCorrespond(evenement.matches)
    media.addEventListener('change', mettreAJour)
    return () => media.removeEventListener('change', mettreAJour)
  }, [requete])

  return correspond
}
