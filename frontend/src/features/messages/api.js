import { api } from '../../lib/api/client.js'

export const listerMessages = (params = {}) => api.get('/messages', { params })
export const envoyerMessage = (payload) => api.post('/messages', payload)
export const listerConfigMessages = () => api.get('/messages/config')
export const enregistrerConfigMessage = (payload) => api.put('/messages/config', payload)
