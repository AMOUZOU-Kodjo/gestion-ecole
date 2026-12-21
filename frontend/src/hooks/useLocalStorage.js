import { useCallback, useState } from 'react'

/**
 * localStorage protégé : une panne de stockage ne doit jamais casser l'écran.
 * @template T
 * @param {string} cle
 * @param {T} valeurParDefaut
 */
export function useLocalStorage(cle, valeurParDefaut) {
  const [valeur, setValeur] = useState(() => {
    try {
      const brute = localStorage.getItem(cle)
      return brute === null ? valeurParDefaut : JSON.parse(brute)
    } catch {
      return valeurParDefaut
    }
  })

  const enregistrer = useCallback(
    /** @param {T} nouvelleValeur */
    (nouvelleValeur) => {
      setValeur(nouvelleValeur)
      try {
        localStorage.setItem(cle, JSON.stringify(nouvelleValeur))
      } catch {
        // Mode privé ou quota atteint : l'état en mémoire reste utilisable.
      }
    },
    [cle],
  )

  return [valeur, enregistrer]
}
