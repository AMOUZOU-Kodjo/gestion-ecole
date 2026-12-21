import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { creerEcole, listerEcoles } from './api.js'

export function useEcoles(params = {}) {
  return useQuery({
    queryKey: ['schools', params],
    queryFn: () => listerEcoles(params),
  })
}

export function useCreerEcole() {
  const client = useQueryClient()
  return useMutation({
    mutationFn: creerEcole,
    onSuccess: () => client.invalidateQueries({ queryKey: ['schools'] }),
  })
}
