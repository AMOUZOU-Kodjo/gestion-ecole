import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  archiverModeleRelance,
  creerModeleRelance,
  listerModelesRelance,
  modifierModeleRelance,
} from '../lib/api/templates.js'

const cle = (includeArchived) => ['reminder-templates', includeArchived]

export function useReminderTemplates(includeArchived = false) {
  return useQuery({
    queryKey: cle(includeArchived),
    queryFn: () => listerModelesRelance(includeArchived),
  })
}

function useInvalidation() {
  const client = useQueryClient()
  return () => {
    client.invalidateQueries({ queryKey: ['reminder-templates'] })
  }
}

export function useCreateReminderTemplate() {
  const invalider = useInvalidation()
  return useMutation({ mutationFn: creerModeleRelance, onSuccess: invalider })
}

export function useUpdateReminderTemplate() {
  const invalider = useInvalidation()
  return useMutation({
    mutationFn: ({ id, ...corps }) => modifierModeleRelance(id, corps),
    onSuccess: invalider,
  })
}

export function useArchiveReminderTemplate() {
  const invalider = useInvalidation()
  return useMutation({ mutationFn: archiverModeleRelance, onSuccess: invalider })
}
