import { api } from '../../lib/api/client.js'

/** @param {object} [params] */
export const listerBaremes = (params = {}) => api.get('/fee-schedules', { params })

/** @param {string} id */
export const obtenirBareme = (id) => api.get(`/fee-schedules/${id}`)

/** @param {object} corps */
export const creerTypeFrais = (corps) => api.post('/fee-types', corps)

/** @param {object} corps */
export const creerBareme = (corps) => api.post('/fee-schedules', corps)

/** @param {string} enrollmentId */
export const genererFrais = (enrollmentId) => api.post(`/enrollments/${enrollmentId}/generate-fees`)

/** @param {string} enrollmentId @param {object} [params] */
export const listerEcheances = (enrollmentId, params = {}) =>
  api.get(`/enrollments/${enrollmentId}/fees`, { params })

/** @param {string} enrollmentId @param {object} corps */
export const creerRemise = (enrollmentId, corps) =>
  api.post(`/enrollments/${enrollmentId}/discounts`, corps)

/** @param {string} enrollmentId @param {object} [params] */
export const listerRemises = (enrollmentId, params = {}) =>
  api.get(`/enrollments/${enrollmentId}/discounts`, { params })
