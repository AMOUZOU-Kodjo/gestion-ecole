import { api } from './client.js'

/** Modèles de relance : endpoint unique partagé entre `followup` et `settings`. */
export const listerModelesRelance = (includeArchived = false) =>
  api.get('/reminder-templates', { params: { include_archived: includeArchived } })
export const creerModeleRelance = (corps) => api.post('/reminder-templates', corps)
export const modifierModeleRelance = (id, corps) => api.patch(`/reminder-templates/${id}`, corps)
export const archiverModeleRelance = (id) => api.delete(`/reminder-templates/${id}`)
