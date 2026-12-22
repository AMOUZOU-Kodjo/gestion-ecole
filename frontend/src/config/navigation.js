import {
  CashIcon,
  CollectIcon,
  DashboardIcon,
  FeesIcon,
  OverdueIcon,
  ReceiptsIcon,
  ReportsIcon,
  SchoolIcon,
  SettingsIcon,
  StudentsIcon,
  UserIcon,
} from '../components/ui/icons.js'

/**
 * Une seule source de vérité pour le menu. Les rôles reprennent exactement
 * ceux autorisés par les routes backend ; aucun droit n'est inventé ici.
 */
export const NAVIGATION = [
  { label: 'Tableau de bord', to: '/tableau-de-bord', icon: DashboardIcon, roles: ['director', 'accountant', 'secretary'] },
  { label: 'Élèves', to: '/eleves', icon: StudentsIcon, roles: ['director', 'secretary'] },
  { label: 'Frais et barèmes', to: '/frais', icon: FeesIcon, roles: ['director', 'secretary'] },
  { label: 'Encaisser', to: '/encaisser', icon: CollectIcon, roles: ['director', 'accountant'] },
  { label: 'Impayés et relances', to: '/impayes', icon: OverdueIcon, roles: ['director', 'accountant', 'secretary'] },
  { label: 'Reçus', to: '/recus', icon: ReceiptsIcon, roles: ['director', 'accountant'] },
  { label: 'Caisse', to: '/caisse', icon: CashIcon, roles: ['director', 'accountant'] },
  { label: 'Notes & présences', to: '/notes', icon: ReportsIcon, roles: ['director', 'secretary', 'teacher'] },
  { label: 'Messages', to: '/messages', icon: ReceiptsIcon, roles: ['director', 'accountant', 'secretary'] },
  { label: 'Rapports', to: '/rapports', icon: ReportsIcon, roles: ['director', 'accountant', 'secretary'] },
  { label: 'Paramètres', to: '/parametres', icon: SettingsIcon, roles: ['director'] },
  { label: 'Écoles', to: '/ecoles', icon: SchoolIcon, roles: ['super_admin'] },
  { label: 'Enseignants & RH', to: '/enseignants', icon: UserIcon, roles: ['director', 'accountant'] },
  { label: 'Mon espace', to: '/tableau-de-bord', icon: DashboardIcon, roles: ['teacher', 'parent', 'student'] },
  { label: 'Mon profil', to: '/profil', icon: UserIcon, roles: ['director', 'accountant', 'secretary', 'teacher', 'parent', 'student', 'super_admin'] },
]

/** @param {{role?: string}|null} utilisateur */
export function navigationPour(utilisateur) {
  if (!utilisateur?.role) return []
  return NAVIGATION.filter((entree) => entree.roles.includes(utilisateur.role))
}
