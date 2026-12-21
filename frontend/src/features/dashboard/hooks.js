import { useQuery } from '@tanstack/react-query'
import { dashboardParClasse, resumeDashboard } from './api.js'

/** @param {'day'|'week'|'month'} period */
export function useDashboardSummary(period = 'month') {
  return useQuery({
    queryKey: ['dashboard', 'summary', period],
    queryFn: () => resumeDashboard(period),
  })
}

/** @param {'day'|'week'|'month'} period */
export function useDashboardByClassroom(period = 'month') {
  return useQuery({
    queryKey: ['dashboard', 'by-classroom', period],
    queryFn: () => dashboardParClasse(period),
  })
}
