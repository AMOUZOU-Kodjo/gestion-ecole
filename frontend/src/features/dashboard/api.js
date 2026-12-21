import { api } from '../../lib/api/client.js'

/** Résumé du tableau de bord. @param {'day'|'week'|'month'} period */
export const resumeDashboard = (period = 'month') => api.get('/dashboard/summary', { params: { period } })

/** Taux de recouvrement par classe. @param {'day'|'week'|'month'} period */
export const dashboardParClasse = (period = 'month') => api.get('/dashboard/by-classroom', { params: { period } })
