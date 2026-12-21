import { api } from '../../lib/api/client.js'

/** Profil de l'école de l'utilisateur connecté. */
export const obtenirEcole = () => api.get('/school')

/** @param {object} corps */
export const modifierEcole = (corps) => api.patch('/school', corps)

/** @param {Record<string, string|number|boolean|undefined>} [params] */
export const listerUtilisateurs = (params = {}) => api.get('/users', { params })

/** @param {object} corps */
export const creerUtilisateur = (corps) => api.post('/users', corps)

/** @param {string} id @param {object} corps */
export const modifierUtilisateur = (id, corps) => api.patch(`/users/${id}`, corps)

/** Désactivation logique (l'API ne supprime pas le compte). @param {string} id */
export const desactiverUtilisateur = (id) => api.delete(`/users/${id}`)
