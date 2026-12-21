import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  clorePromesse,
  creerPromesse,
  listerImpayes,
  listerPromesses,
  listerRelances,
  marquerEnvoyee,
  modifierPromesse,
  modifierRelance,
  preparerRelances,
} from './api.js'

const PAGE = { page: 1, page_size: 50 }

/**
 * @param {object} params Filtres de la liste des impayés.
 * @param {object} [options] Options TanStack Query (ex: enabled).
 */
export function useOverdue(params = {}, options = {}) {
  return useQuery({
    queryKey: ['overdue', params],
    queryFn: () => listerImpayes(params),
    ...options,
  })
}

/** @param {object} params Filtres de la file de relances. */
export function useReminders(params = PAGE) {
  return useQuery({
    queryKey: ['reminders', params],
    queryFn: () => listerRelances(params),
  })
}

/** @param {object} params Filtres des promesses. */
export function usePromises(params = PAGE) {
  return useQuery({
    queryKey: ['payment-promises', params],
    queryFn: () => listerPromesses(params),
  })
}

function useInvalidationSuivi() {
  const client = useQueryClient()
  return () => {
    client.invalidateQueries({ queryKey: ['overdue'] })
    client.invalidateQueries({ queryKey: ['reminders'] })
    client.invalidateQueries({ queryKey: ['payment-promises'] })
    client.invalidateQueries({ queryKey: ['dashboard'] })
  }
}

export function usePrepareReminders() {
  const invalider = useInvalidationSuivi()
  return useMutation({ mutationFn: preparerRelances, onSuccess: invalider })
}

export function useUpdateReminder() {
  const invalider = useInvalidationSuivi()
  return useMutation({ mutationFn: ({ id, ...corps }) => modifierRelance(id, corps), onSuccess: invalider })
}

export function useMarkReminderSent() {
  const invalider = useInvalidationSuivi()
  return useMutation({ mutationFn: marquerEnvoyee, onSuccess: invalider })
}

export function useCreatePromise() {
  const invalider = useInvalidationSuivi()
  return useMutation({ mutationFn: creerPromesse, onSuccess: invalider })
}

export function useUpdatePromise() {
  const invalider = useInvalidationSuivi()
  return useMutation({ mutationFn: ({ id, ...corps }) => modifierPromesse(id, corps), onSuccess: invalider })
}

export function useClosePromise() {
  const invalider = useInvalidationSuivi()
  return useMutation({ mutationFn: ({ id, ...corps }) => clorePromesse(id, corps), onSuccess: invalider })
}
