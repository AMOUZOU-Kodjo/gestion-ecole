/** @param {number | null | undefined} valeur */
export function formatFcfa(valeur) {
  if (valeur === null || valeur === undefined) return '—'
  const nombre = new Intl.NumberFormat('fr-FR', { maximumFractionDigits: 0 }).format(valeur)
  return `${nombre}\u202fFCFA`
}

/**
 * Date `YYYY-MM-DD` ou horodatage ISO, sans décalage de fuseau.
 * @param {string | null | undefined} valeur
 * @param {{ avecHeure?: boolean }} [options]
 */
export function formatDateFr(valeur, options = {}) {
  if (!valeur) return '—'
  const date = new Date(valeur)
  if (Number.isNaN(date.getTime())) return '—'
  const format = {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
    timeZone: 'UTC',
    ...(options.avecHeure ? { hour: '2-digit', minute: '2-digit' } : {}),
  }
  return new Intl.DateTimeFormat('fr-FR', format).format(date)
}

/**
 * Normalise un numéro togolais pour l'affichage et les liens wa.me.
 * La règle métier reste côté API : ceci ne juge pas de la validité d'une relance.
 * @param {string | null | undefined} valeur
 */
export function normalizeTogoPhone(valeur) {
  if (!valeur) return ''
  let chiffres = valeur.replace(/\D/g, '')
  if (chiffres.startsWith('00')) chiffres = chiffres.slice(2)
  if (chiffres.length === 8) return `228${chiffres}`
  if (chiffres.length === 11 && chiffres.startsWith('228')) return chiffres
  throw new Error('Numéro togolais invalide : 8 chiffres ou indicatif 228 attendu.')
}
