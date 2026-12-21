import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  approuverAnnulation,
  approuverCloture,
  creerCloture,
  creerMouvementCaisse,
  demanderAnnulation,
  lireSituationEleve,
  listerClotures,
  listerDemandesAnnulation,
  listerMouvementsCaisse,
  listerPaiements,
  listerRecus,
  payer,
  rechercherEleves,
  rejeterAnnulation,
  resumeMouvementsCaisse,
} from './api.js'

export function usePaiements(params) {
  return useQuery({ queryKey: ['payments', params], queryFn: () => listerPaiements(params) })
}

export function useRecus(params) {
  return useQuery({ queryKey: ['receipts', params], queryFn: () => listerRecus(params) })
}

export function useClotures(params) {
  return useQuery({ queryKey: ['cash-closings', params], queryFn: () => listerClotures(params) })
}

export function useMouvementsCaisse(params) {
  return useQuery({ queryKey: ['cash-entries', params], queryFn: () => listerMouvementsCaisse(params) })
}

export function useResumeCaisse() {
  return useQuery({ queryKey: ['cash-entries', 'summary'], queryFn: () => resumeMouvementsCaisse() })
}

export function useCreerMouvementCaisse() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: creerMouvementCaisse,
    onSuccess: () => Promise.all([
      queryClient.invalidateQueries({ queryKey: ['cash-entries'] }),
      queryClient.invalidateQueries({ queryKey: ['dashboard'] }),
    ]),
  })
}


export function useDemandesAnnulation(params) {
  return useQuery({
    queryKey: ['cancellation-requests', params],
    queryFn: () => listerDemandesAnnulation(params),
  })
}

export function useRechercheEleves(q) {
  return useQuery({
    queryKey: ['students', 'search', q],
    queryFn: () => rechercherEleves(q),
    enabled: Boolean(q && q.trim().length >= 2),
  })
}

export function useSituationEleve(studentId) {
  return useQuery({
    queryKey: ['student', studentId, 'statement'],
    queryFn: () => lireSituationEleve(studentId),
    enabled: Boolean(studentId),
  })
}

function invaliderPaiements(queryClient) {
  return Promise.all([
    queryClient.invalidateQueries({ queryKey: ['payments'] }),
    queryClient.invalidateQueries({ queryKey: ['receipts'] }),
    queryClient.invalidateQueries({ queryKey: ['cash-closings'] }),
    queryClient.invalidateQueries({ queryKey: ['cancellation-requests'] }),
    queryClient.invalidateQueries({ queryKey: ['student'] }),
    queryClient.invalidateQueries({ queryKey: ['dashboard'] }),
    queryClient.invalidateQueries({ queryKey: ['overdue'] }),
  ])
}

export function usePayer() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ corps, cleIdempotence }) => payer(corps, cleIdempotence),
    onSuccess: () => invaliderPaiements(queryClient),
  })
}

export function useCreerCloture() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: creerCloture,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['cash-closings'] }),
  })
}

export function useApprouverCloture() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (id) => approuverCloture(id),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['cash-closings'] }),
  })
}

export function useDemanderAnnulation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ paymentId, reason }) => demanderAnnulation(paymentId, reason),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['cancellation-requests'] }),
  })
}

export function useApprouverAnnulation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id, reason }) => approuverAnnulation(id, reason),
    onSuccess: () => invaliderPaiements(queryClient),
  })
}

export function useRejeterAnnulation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id, reason }) => rejeterAnnulation(id, reason),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['cancellation-requests'] }),
  })
}
