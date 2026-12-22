import { api } from '../../lib/api/client.js'

export const listerEnseignants = () => api.get('/teachers')
export const lireProfilEnseignant = (userId) => api.get(`/teachers/${userId}/profile`)
export const enregistrerProfilEnseignantAdmin = (userId, corps) =>
  api.put(`/teachers/${userId}/profile`, corps)
export const ajouterPaiementEnseignant = (corps) => api.post('/teachers/payments', corps)
export const ajouterCreneau = (corps) => api.post('/timetable', corps)

export const lireEspaceEnseignant = () => api.get('/teachers/me')
export const listerEmploiDuTemps = (params = {}) => api.get('/timetable', { params })
