import { api, telecharger } from '../../lib/api/client.js'

export const listerMatieres = (params = {}) => api.get('/subjects', { params })
export const creerMatiere = (payload) => api.post('/subjects', payload)
export const modifierMatiere = (id, payload) => api.patch(`/subjects/${id}`, payload)
export const enregistrerNote = (payload) => api.post('/grades', payload)
export const listerNotes = (params = {}) => api.get('/grades', { params })
export const lireBulletin = (studentId, termId) => api.get(`/report-cards/${studentId}`, { params: { term_id: termId } })
export const telechargerBulletinPdf = (studentId, termId) =>
  telecharger(`/report-cards/${studentId}/pdf`, { term_id: termId }, `bulletin-${studentId}.pdf`)

export const enregistrerPresence = (payload) => api.post('/attendances', payload)
export const listerPresences = (params = {}) => api.get('/attendances', { params })
