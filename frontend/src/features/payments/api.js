import { api } from '../../lib/api/client.js'

/**
 * Encaisse un paiement. L'en-tête Idempotency-Key est obligatoire (règle M4).
 * @param {object} corps
 * @param {string} cleIdempotence
 */
export function payer(corps, cleIdempotence) {
  return api.post('/payments', corps, { headers: { 'Idempotency-Key': cleIdempotence } })
}

/** @param {object} [params] */
export function listerPaiements(params = {}) {
  return api.get('/payments', { params })
}

/** @param {object} [params] */
export function listerRecus(params = {}) {
  return api.get('/receipts', { params })
}

/**
 * Retrouve le reçu lié à un paiement en paginant `/receipts` (max 20 pages de 200).
 * @param {string} paymentId
 * @returns {Promise<object | null>}
 */
export async function trouverRecuParPaiement(paymentId) {
  const taillePage = 200
  const maxPages = 20
  for (let page = 1; page <= maxPages; page += 1) {
    const resultat = await listerRecus({ page, page_size: taillePage })
    const items = resultat?.items || []
    const recu = items.find((item) => item.payment_id === paymentId)
    if (recu) return recu
    const total = resultat?.total ?? 0
    if (page * taillePage >= total || items.length === 0) return null
  }
  return null
}

/** @param {object} [params] */
export function listerClotures(params = {}) {
  return api.get('/cash-closings', { params })
}

/** @param {object} corps */
export function creerCloture(corps) {
  return api.post('/cash-closings', corps)
}

/** @param {string} id */
export function approuverCloture(id) {
  return api.post(`/cash-closings/${id}/approve`)
}

/** @param {object} [params] */
export function listerDemandesAnnulation(params = {}) {
  return api.get('/cancellation-requests', { params })
}

/**
 * @param {string} paymentId
 * @param {string} reason
 */
export function demanderAnnulation(paymentId, reason) {
  return api.post(`/payments/${paymentId}/cancellation-requests`, { reason })
}

/**
 * @param {string} id
 * @param {string} [reason]
 */
export function approuverAnnulation(id, reason) {
  return api.post(`/cancellation-requests/${id}/approve`, reason ? { reason } : {})
}

/**
 * @param {string} id
 * @param {string} [reason]
 */
export function rejeterAnnulation(id, reason) {
  return api.post(`/cancellation-requests/${id}/reject`, reason ? { reason } : {})
}

/** @param {object} [params] */
export function listerMouvementsCaisse(params = {}) {
  return api.get('/cash-entries', { params })
}

export function resumeMouvementsCaisse() {
  return api.get('/cash-entries/summary')
}

/** @param {object} corps */
export function creerMouvementCaisse(corps) {
  return api.post('/cash-entries', corps)
}

/** @param {'csv'|'xlsx'} format */
export function telechargerMouvementsCaisse(format = 'csv') {
  return api.getBlob(`/cash-entries/export?format=${encodeURIComponent(format)}`)
}

/** @param {string} q */
export function rechercherEleves(q) {
  return api.get('/students/search', { params: { q, page: 1, page_size: 20 } })
}

/** @param {string} studentId */
export function lireSituationEleve(studentId) {
  return api.get(`/students/${studentId}/statement`)
}

/**
 * @param {string} studentId
 * @param {object} [params]
 */
export function listerInscriptionsEleve(studentId, params = {}) {
  return api.get(`/students/${studentId}/enrollments`, { params })
}
