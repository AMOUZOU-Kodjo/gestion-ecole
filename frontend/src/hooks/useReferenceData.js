import { useQuery } from '@tanstack/react-query'
import { listerAnnees, listerClasses, listerNiveaux, listerTypesFrais } from '../lib/api/reference.js'

const PAGE = { page: 1, page_size: 200 }

export const useAnnees = () =>
  useQuery({ queryKey: ['academic-years'], queryFn: () => listerAnnees(PAGE) })

export const useNiveaux = () =>
  useQuery({ queryKey: ['levels'], queryFn: () => listerNiveaux(PAGE) })

export const useClasses = (academicYearId) =>
  useQuery({
    queryKey: ['classrooms', academicYearId || 'all'],
    queryFn: () => listerClasses(academicYearId ? { ...PAGE, academic_year_id: academicYearId } : PAGE),
  })

export const useTypesFrais = () =>
  useQuery({ queryKey: ['fee-types'], queryFn: () => listerTypesFrais(PAGE) })
