import { Navigate, Outlet, useLocation } from 'react-router-dom'
import { useAuth } from './auth-context.js'
import { Spinner } from '../components/ui/Spinner.jsx'
import { hasAnyRole } from '../lib/permissions.js'

/** @param {{roles?: readonly string[]}} props */
export function ProtectedRoute({ roles }) {
  const { utilisateur, statut } = useAuth()
  const emplacement = useLocation()

  if (statut === 'loading') return <Spinner label="Vérification de la session…" />
  if (statut === 'anonymous') {
    return <Navigate to="/connexion" replace state={{ from: emplacement.pathname }} />
  }
  if (roles && !hasAnyRole(utilisateur, roles)) {
    return <Navigate to="/acces-refuse" replace />
  }
  return <Outlet />
}
