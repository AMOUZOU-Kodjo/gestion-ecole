import { api } from '../../lib/api/client.js'

export const creerTuteur = (corps) => api.post('/guardians', corps)
export const lierTuteur = (studentId, corps) =>
  api.post(`/students/${studentId}/guardians`, corps)
