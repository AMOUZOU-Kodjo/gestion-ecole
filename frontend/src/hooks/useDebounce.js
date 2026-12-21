import { useEffect, useState } from 'react'

/**
 * @template T
 * @param {T} valeur
 * @param {number} [delai]
 */
export function useDebounce(valeur, delai = 300) {
  const [valeurDifferee, setValeurDifferee] = useState(valeur)

  useEffect(() => {
    const minuteur = setTimeout(() => setValeurDifferee(valeur), delai)
    return () => clearTimeout(minuteur)
  }, [valeur, delai])

  return valeurDifferee
}
