import { api } from '../../lib/api/client.js'

/** @param {Record<string, string|number|boolean|undefined>} [params] */
export const listerEcoles = (params = {}) => api.get('/schools', { params })

/** @param {object} corps */
export const creerEcole = (corps) => api.post('/schools', corps)
