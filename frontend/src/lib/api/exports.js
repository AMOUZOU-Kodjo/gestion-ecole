import { telecharger } from './client.js'

/** Téléchargements protégés : le jeton Bearer est ajouté par le client commun. */
export const telechargerEncaissements = (format) =>
  telecharger('/exports/payments', { format }, `encaissements.${format}`)

/** @param {object} filtres Filtres identiques à ceux de `GET /overdue`. */
export const telechargerImpayes = (format, filtres = {}) =>
  telecharger('/exports/overdue', { format, ...filtres }, `impayes.${format}`)

export const telechargerSituation = (studentId, format, matricule = 'eleve') =>
  telecharger(`/students/${studentId}/statement`, { format }, `situation-${matricule}.${format}`)

export const telechargerRecu = (receiptId, numero = 'recu') =>
  telecharger(`/receipts/${receiptId}/pdf`, {}, `${numero}.pdf`)
