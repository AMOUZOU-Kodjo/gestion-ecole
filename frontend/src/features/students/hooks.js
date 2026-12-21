import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  chercherEleves,
  creerEleve,
  importerEleves,
  listerEleves,
  listerInscriptions,
  listerTuteurs,
  modifierEleve,
  obtenirEleve,
  obtenirSituation,
} from './api.js'

/** @param {object} params */
export const useEleves = (params) =>
  useQuery({
    queryKey: ['students', params],
    queryFn: () => listerEleves(params),
    placeholderData: keepPreviousData,
  })

/**
 * @param {string} q
 * @param {boolean} [actif]
 */
export const useRechercheEleves = (q, actif = true) =>
  useQuery({
    queryKey: ['students', 'search', q],
    queryFn: () => chercherEleves({ q, page: 1, page_size: 20 }),
    enabled: actif && q.trim().length >= 2,
    placeholderData: keepPreviousData,
  })

/** @param {string|undefined} id */
export const useEleve = (id) =>
  useQuery({
    queryKey: ['student', id],
    queryFn: () => obtenirEleve(id),
    enabled: Boolean(id),
  })

/** @param {string|undefined} id */
export const useInscriptions = (id) =>
  useQuery({
    queryKey: ['student', id, 'enrollments'],
    queryFn: () => listerInscriptions(id, { page: 1, page_size: 100 }),
    enabled: Boolean(id),
  })

/** @param {string|undefined} id */
export const useTuteurs = (id) =>
  useQuery({
    queryKey: ['student', id, 'guardians'],
    queryFn: () => listerTuteurs(id, { page: 1, page_size: 100 }),
    enabled: Boolean(id),
  })

/** @param {string|undefined} id */
export const useSituationEleve = (id) =>
  useQuery({
    queryKey: ['student', id, 'statement'],
    queryFn: () => obtenirSituation(id),
    enabled: Boolean(id),
  })

export const useCreerEleve = () => {
  const client = useQueryClient()
  return useMutation({
    mutationFn: (corps) => creerEleve(corps),
    onSuccess: () => client.invalidateQueries({ queryKey: ['students'] }),
  })
}

export const useModifierEleve = () => {
  const client = useQueryClient()
  return useMutation({
    mutationFn: ({ id, corps }) => modifierEleve(id, corps),
    onSuccess: (_donnees, variables) => {
      client.invalidateQueries({ queryKey: ['students'] })
      client.invalidateQueries({ queryKey: ['student', variables.id] })
    },
  })
}

export const useImporterEleves = () => {
  const client = useQueryClient()
  return useMutation({
    mutationFn: ({ fichier, dryRun }) => importerEleves(fichier, dryRun),
    onSuccess: (_donnees, variables) => {
      if (!variables.dryRun) client.invalidateQueries({ queryKey: ['students'] })
    },
  })
}
