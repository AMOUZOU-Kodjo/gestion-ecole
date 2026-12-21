import { api } from '../../lib/api/client.js'

/** Liste paginée des échéances en retard. @param {object} params */
export const listerImpayes = (params = {}) => api.get('/overdue', { params })

/** Prépare des relances (texte + lien WhatsApp), sans envoi automatique. */
export const preparerRelances = (corps) => api.post('/reminders/prepare', corps)

/** File de suivi des relances. @param {object} params */
export const listerRelances = (params = {}) => api.get('/reminders', { params })

/** Modifie un brouillon de relance (statut pending uniquement). */
export const modifierRelance = (id, corps) => api.patch(`/reminders/${id}`, corps)

/** Confirme l'envoi manuel d'une relance. */
export const marquerEnvoyee = (id) => api.post(`/reminders/${id}/mark-sent`)

/** Liste paginée des promesses de paiement. @param {object} params */
export const listerPromesses = (params = {}) => api.get('/payment-promises', { params })

/** Enregistre une promesse de paiement. */
export const creerPromesse = (corps) => api.post('/payment-promises', corps)

/** Modifie une promesse encore en attente. */
export const modifierPromesse = (id, corps) => api.patch(`/payment-promises/${id}`, corps)

/** Clôture manuellement une promesse (honorée ou annulée). */
export const clorePromesse = (id, corps) => api.post(`/payment-promises/${id}/close`, corps)
