import { LogoutIcon, MenuIcon } from '../ui/icons.js'
import { IconButton } from '../ui/IconButton.jsx'

const ROLES = {
  super_admin: 'Super-administrateur',
  director: 'Directeur',
  accountant: 'Comptable',
  secretary: 'Secrétaire',
  teacher: 'Enseignant',
  parent: 'Parent',
}

/** @param {{menuOuvert: boolean, onOpenMenu: () => void, utilisateur: object|null, nomEcole?: string, onLogout: () => void}} props */
export function Topbar({ menuOuvert, onOpenMenu, utilisateur, nomEcole, onLogout }) {
  return (
    <header className="sticky top-0 z-20 flex min-h-16 items-center justify-between gap-3 border-b border-border bg-surface px-4 sm:px-6">
      <div className="flex min-w-0 items-center gap-3">
        <IconButton
          label="Ouvrir le menu"
          icon={MenuIcon}
          onClick={onOpenMenu}
          aria-expanded={menuOuvert}
          aria-controls="navigation-principale"
          className="lg:hidden"
        />
        <div className="min-w-0">
          <p className="truncate text-sm font-bold text-text sm:text-base">{nomEcole || 'Gestion scolaire'}</p>
          <p className="truncate text-xs text-text-muted">
            {utilisateur?.full_name || 'Utilisateur'} · {ROLES[utilisateur?.role] || utilisateur?.role || '—'}
          </p>
        </div>
      </div>
      <IconButton label="Se déconnecter" icon={LogoutIcon} onClick={onLogout} />
    </header>
  )
}
