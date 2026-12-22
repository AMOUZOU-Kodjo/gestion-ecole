/** Rôles renvoyés par `/api/v1/me`. */
export const ROLES = Object.freeze({
  SUPER_ADMIN: 'super_admin',
  DIRECTOR: 'director',
  ACCOUNTANT: 'accountant',
  SECRETARY: 'secretary',
  TEACHER: 'teacher',
  PARENT: 'parent',
  STUDENT: 'student',
})

/** Droits d'écriture exposés dans l'interface ; la lecture est autorisée par l'API. */
export const PERMISSIONS = Object.freeze({
  manageStudents: ['director', 'secretary'], /** Le Directeur et le sécrétaire ont la permission de gestion des étudiants */
  manageFees: ['director', 'secretary'],
  collect: ['director', 'accountant'],
  manageCash: ['director', 'accountant'],
  manageSettings: ['director'],
  manageReminders: ['director', 'accountant'],
  readFollowup: ['director', 'accountant', 'secretary'],
})

/**
 * @param {{ role?: string } | null} utilisateur
 * @param {readonly string[]} roles
 */
export function hasAnyRole(utilisateur, roles) {
  return Boolean(utilisateur?.role && roles.includes(utilisateur.role))
}

/**
 * @param {{ role?: string } | null} utilisateur
 * @param {keyof typeof PERMISSIONS} permission
 */
export function peut(utilisateur, permission) {
  return hasAnyRole(utilisateur, PERMISSIONS[permission])
}
