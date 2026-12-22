import { api } from '../../lib/api/client.js'

export const lirePortailParent = () => api.get('/portal/me')
