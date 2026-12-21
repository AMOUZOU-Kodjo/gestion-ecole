import { api } from './client.js'

/** Données de référence partagées par plusieurs écrans (aucune règle métier). */
export const listerAnnees = (params = {}) => api.get('/academic-years', { params })
export const listerNiveaux = (params = {}) => api.get('/levels', { params })
export const listerClasses = (params = {}) => api.get('/classrooms', { params })
export const listerTypesFrais = (params = {}) => api.get('/fee-types', { params })
