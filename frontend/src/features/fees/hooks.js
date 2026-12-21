import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from '../../lib/api/client.js'
import {
  creerBareme,
  creerRemise,
  creerTypeFrais,
  genererFrais,
  listerBaremes,
  listerEcheances,
  listerRemises,
  obtenirBareme,
} from './api.js'

/** @param {object} params */
export const useBaremes = (params) =>
  useQuery({
    queryKey: ['fee-schedules', params],
    queryFn: () => listerBaremes(params),
    placeholderData: keepPreviousData,
  })

/** @param {string|undefined} id */
export const useBareme = (id) =>
  useQuery({
    queryKey: ['fee-schedules', id],
    queryFn: () => obtenirBareme(id),
    enabled: Boolean(id),
  })

export const useCreerTypeFrais = () => {
  const client = useQueryClient()
  return useMutation({
    mutationFn: (corps) => creerTypeFrais(corps),
    onSuccess: () => client.invalidateQueries({ queryKey: ['fee-types'] }),
  })
}

export const useCreerBareme = () => {
  const client = useQueryClient()
  return useMutation({
    mutationFn: (corps) => creerBareme(corps),
    onSuccess: () => client.invalidateQueries({ queryKey: ['fee-schedules'] }),
  })
}

/**
 * Recherche d'élèves pour la génération des frais (sans dépendre d'une autre feature).
 * @param {string} q
 */
export const useRechercheElevesFrais = (q) =>
  useQuery({
    queryKey: ['fees', 'student-search', q],
    queryFn: () => api.get('/students/search', { params: { q, page: 1, page_size: 10 } }),
    enabled: q.trim().length >= 2,
    placeholderData: keepPreviousData,
  })

/** @param {string|undefined} studentId */
export const useInscriptionsEleve = (studentId) =>
  useQuery({
    queryKey: ['fees', 'student-enrollments', studentId],
    queryFn: () => api.get(`/students/${studentId}/enrollments`, { params: { page: 1, page_size: 100 } }),
    enabled: Boolean(studentId),
  })

/** @param {string|undefined} enrollmentId */
export const useEcheances = (enrollmentId) =>
  useQuery({
    queryKey: ['student-fees', enrollmentId],
    queryFn: () => listerEcheances(enrollmentId, { page: 1, page_size: 200 }),
    enabled: Boolean(enrollmentId),
  })

/** @param {string|undefined} enrollmentId */
export const useRemises = (enrollmentId) =>
  useQuery({
    queryKey: ['discounts', enrollmentId],
    queryFn: () => listerRemises(enrollmentId, { page: 1, page_size: 100 }),
    enabled: Boolean(enrollmentId),
  })

export const useGenererFrais = () => {
  const client = useQueryClient()
  return useMutation({
    mutationFn: (enrollmentId) => genererFrais(enrollmentId),
    onSuccess: (_donnees, enrollmentId) => {
      client.invalidateQueries({ queryKey: ['student-fees', enrollmentId] })
      client.invalidateQueries({ queryKey: ['fee-schedules'] })
    },
  })
}

export const useCreerRemise = () => {
  const client = useQueryClient()
  return useMutation({
    mutationFn: ({ enrollmentId, corps }) => creerRemise(enrollmentId, corps),
    onSuccess: (_donnees, variables) => {
      client.invalidateQueries({ queryKey: ['discounts', variables.enrollmentId] })
      client.invalidateQueries({ queryKey: ['student-fees', variables.enrollmentId] })
    },
  })
}
