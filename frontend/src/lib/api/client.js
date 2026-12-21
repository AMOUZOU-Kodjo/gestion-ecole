/**
 * Client API unique. Le jeton d'accès reste en mémoire ; le jeton de
 * rafraîchissement est un cookie httpOnly géré par le navigateur.
 */

const BASE = import.meta.env.VITE_API_URL || ''
const API = `${BASE.replace(/\/$/, '')}/api/v1`

let accessToken = null
let refreshEnCours = null

export class ApiClientError extends Error {
  /** @param {number} status @param {string} code @param {string} message @param {object} details */
  constructor(status, code, message, details = {}) {
    super(message)
    this.name = 'ApiClientError'
    this.status = status
    this.code = code
    this.details = details
  }
}

/** @param {string | null} jeton */
export function setAccessToken(jeton) {
  accessToken = jeton
}

export function getAccessToken() {
  return accessToken
}

function signalerExpiration() {
  accessToken = null
  if (typeof window !== 'undefined') {
    window.dispatchEvent(new CustomEvent('auth:expired'))
  }
}

/** @returns {Promise<import('./types.js').TokenResponse>} */
export function refreshAccessToken() {
  if (!refreshEnCours) {
    refreshEnCours = fetch(`${API}/auth/refresh`, {
      method: 'POST',
      credentials: 'include',
      headers: { Accept: 'application/json' },
    })
      .then(async (reponse) => {
        if (!reponse.ok) throw await lireErreur(reponse)
        const donnees = await reponse.json()
        setAccessToken(donnees.access_token)
        return donnees
      })
      .catch((erreur) => {
        signalerExpiration()
        throw erreur
      })
      .finally(() => {
        refreshEnCours = null
      })
  }
  return refreshEnCours
}

/**
 * @param {string} chemin
 * @param {Record<string, string|number|boolean|null|undefined>} [params]
 */
function construireUrl(chemin, params = {}) {
  const url = new URL(`${API}${chemin}`, typeof window === 'undefined' ? 'http://localhost' : window.location.origin)
  for (const [cle, valeur] of Object.entries(params)) {
    if (valeur !== undefined && valeur !== null && valeur !== '') url.searchParams.set(cle, String(valeur))
  }
  return url.toString()
}

/**
 * @param {string} chemin
 * @param {{
 *   method?: string, body?: unknown, params?: object, headers?: object,
 *   signal?: AbortSignal, skipAuth?: boolean, skipRefresh?: boolean, brut?: boolean
 * }} [options]
 */
async function envoyer(chemin, options = {}) {
  const enTetes = { Accept: 'application/json', ...(options.headers || {}) }
  const estFormulaire = typeof FormData !== 'undefined' && options.body instanceof FormData
  if (options.body !== undefined && !estFormulaire) enTetes['Content-Type'] = 'application/json'
  if (!options.skipAuth && accessToken) enTetes.Authorization = `Bearer ${accessToken}`

  return fetch(construireUrl(chemin, options.params), {
    method: options.method || 'GET',
    credentials: 'include',
    headers: enTetes,
    body:
      options.body === undefined
        ? undefined
        : estFormulaire
          ? options.body
          : JSON.stringify(options.body),
    signal: options.signal,
  })
}

/** @param {Response} reponse */
async function lireErreur(reponse) {
  let corps = null
  try {
    corps = await reponse.json()
  } catch {
    // Réponse HTML ou vide : on garde un message générique.
  }
  const erreur = corps?.error || {}
  return new ApiClientError(
    reponse.status,
    erreur.code || 'REQUEST_FAILED',
    erreur.message || `Erreur ${reponse.status}`,
    erreur.details || {},
  )
}

/**
 * Appel JSON avec rafraîchissement automatique du jeton en cas de 401.
 * @template T
 * @param {string} chemin
 * @param {object} [options]
 * @returns {Promise<T>}
 */
export async function request(chemin, options = {}) {
  let reponse = await envoyer(chemin, options)

  if (reponse.status === 401 && !options.skipAuth && !options.skipRefresh) {
    try {
      await refreshAccessToken()
      reponse = await envoyer(chemin, options)
    } catch (erreur) {
      if (erreur instanceof ApiClientError) throw erreur
      throw await lireErreur(reponse)
    }
  }

  if (!reponse.ok) throw await lireErreur(reponse)
  if (options.brut) return reponse
  if (reponse.status === 204) return null
  return reponse.json()
}

/**
 * Télécharger un fichier protégé par le jeton Bearer (un `<a>` nu ne le porte pas).
 * @param {string} chemin
 * @param {object} [params]
 * @param {string} [nomParDefaut]
 */
export async function telecharger(chemin, params = {}, nomParDefaut = 'export') {
  const reponse = await request(chemin, { params, brut: true })
  const contenu = await reponse.blob()
  const disposition = reponse.headers.get('Content-Disposition') || ''
  const nom = /filename="?([^";]+)"?/i.exec(disposition)?.[1] || nomParDefaut
  const url = URL.createObjectURL(contenu)
  const lien = document.createElement('a')
  lien.href = url
  lien.download = nom
  document.body.appendChild(lien)
  lien.click()
  lien.remove()
  setTimeout(() => URL.revokeObjectURL(url), 0)
}

export const api = {
  get: (chemin, options = {}) => request(chemin, { ...options, method: 'GET' }),
  post: (chemin, body, options = {}) => request(chemin, { ...options, method: 'POST', body }),
  patch: (chemin, body, options = {}) => request(chemin, { ...options, method: 'PATCH', body }),
  delete: (chemin, options = {}) => request(chemin, { ...options, method: 'DELETE' }),
}
