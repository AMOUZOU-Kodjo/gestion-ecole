import { api } from '../../lib/api/client.js'

/** @param {object} [params] */
export const listerEleves = (params = {}) => api.get('/students', { params })

/** @param {object} params */
export const chercherEleves = (params = {}) => api.get('/students/search', { params })

/** @param {string} id */
export const obtenirEleve = (id) => api.get(`/students/${id}`)

/** @param {object} corps */
export const creerEleve = (corps) => api.post('/students', corps)

/** @param {string} id @param {object} corps */
export const modifierEleve = (id, corps) => api.patch(`/students/${id}`, corps)

/**
 * @param {File} fichier
 * @param {boolean} dryRun
 */
export const importerEleves = (fichier, dryRun) => {
  const corps = new FormData()
  corps.append('fichier', fichier)
  return api.post('/students/import', corps, { params: { dry_run: dryRun } })
}

/** @param {string} studentId @param {object} [params] */
export const listerInscriptions = (studentId, params = {}) =>
  api.get(`/students/${studentId}/enrollments`, { params })

/** @param {string} studentId @param {object} [params] */
export const listerTuteurs = (studentId, params = {}) =>
  api.get(`/students/${studentId}/guardians`, { params })

/** @param {string} studentId */
export const obtenirSituation = (studentId) => api.get(`/students/${studentId}/statement`)
