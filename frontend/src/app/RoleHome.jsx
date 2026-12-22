import { useAuth } from './auth-context.js'
import { HomePage } from './HomePage.jsx'
import { hasAnyRole, PERMISSIONS } from '../lib/permissions.js'
import { DashboardPage } from '../features/dashboard/pages/DashboardPage.jsx'
import { ParentPortalPage } from '../features/portal/pages/ParentPortalPage.jsx'
import { TeacherSpacePage } from '../features/teachers/pages/TeacherSpacePage.jsx'

/** Accueil selon le rôle : dashboard gestion, portail parent, ou espace minimal. */
export function RoleHome() {
  const { utilisateur } = useAuth()
  if (hasAnyRole(utilisateur, PERMISSIONS.readFollowup)) return <DashboardPage />
  if (utilisateur?.role === 'parent' || utilisateur?.role === 'student') return <ParentPortalPage />
  if (utilisateur?.role === 'teacher') return <TeacherSpacePage />
  return <HomePage />
}
