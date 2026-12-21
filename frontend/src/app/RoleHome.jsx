import { useAuth } from './auth-context.js'
import { HomePage } from './HomePage.jsx'
import { hasAnyRole, PERMISSIONS } from '../lib/permissions.js'
import { DashboardPage } from '../features/dashboard/pages/DashboardPage.jsx'

/** L'accueil est le dashboard pour les rôles autorisés par D028, sinon un espace minimal. */
export function RoleHome() {
  const { utilisateur } = useAuth()
  return hasAnyRole(utilisateur, PERMISSIONS.readFollowup) ? <DashboardPage /> : <HomePage />
}
