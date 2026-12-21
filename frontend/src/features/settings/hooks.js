import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  creerUtilisateur,
  desactiverUtilisateur,
  listerUtilisateurs,
  modifierEcole,
  modifierUtilisateur,
  obtenirEcole,
} from './api.js'

export function useEcole() {
  return useQuery({
    queryKey: ['school'],
    queryFn: obtenirEcole,
  })
}

export function useModifierEcole() {
  const client = useQueryClient()
  return useMutation({
    mutationFn: modifierEcole,
    onSuccess: () => client.invalidateQueries({ queryKey: ['school'] }),
  })
}

export function useUtilisateurs(params = {}) {
  return useQuery({
    queryKey: ['users', params],
    queryFn: () => listerUtilisateurs(params),
  })
}

function useInvalidationUtilisateurs() {
  const client = useQueryClient()
  return () => client.invalidateQueries({ queryKey: ['users'] })
}

export function useCreerUtilisateur() {
  const invalider = useInvalidationUtilisateurs()
  return useMutation({ mutationFn: creerUtilisateur, onSuccess: invalider })
}

export function useModifierUtilisateur() {
  const invalider = useInvalidationUtilisateurs()
  return useMutation({
    mutationFn: ({ id, ...corps }) => modifierUtilisateur(id, corps),
    onSuccess: invalider,
  })
}

export function useDesactiverUtilisateur() {
  const invalider = useInvalidationUtilisateurs()
  return useMutation({ mutationFn: desactiverUtilisateur, onSuccess: invalider })
}
