import { api } from '../../lib/api/client.js'

export const demanderReinitialisation = (identifier) =>
  api.post('/auth/password/forgot', { identifier }, { skipAuth: true, skipRefresh: true })

export const reinitialiserMotDePasse = (token, newPassword) =>
  api.post('/auth/password/reset', { token, new_password: newPassword }, { skipAuth: true, skipRefresh: true })
