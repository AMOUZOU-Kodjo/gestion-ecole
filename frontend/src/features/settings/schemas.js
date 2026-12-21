import { z } from 'zod'

const texteOptionnel = z.string().trim().optional().or(z.literal(''))

/** Profil école : tous les champs sont optionnels côté modification, nom requis si saisi. */
export const schemaEcole = z.object({
  name: z.string().trim().min(1, 'Le nom de l’école est requis.').max(200, '200 caractères maximum.'),
  logo_url: texteOptionnel,
  address: texteOptionnel,
  phone: texteOptionnel,
  receipt_header: texteOptionnel,
})

/** Rôles qu'un directeur peut attribuer (jamais super_admin). */
export const ROLES_UTILISATEUR = [
  { value: 'director', label: 'Directeur' },
  { value: 'accountant', label: 'Comptable' },
  { value: 'secretary', label: 'Secrétaire' },
  { value: 'teacher', label: 'Enseignant' },
  { value: 'parent', label: 'Parent' },
]

const roleUtilisateur = z.enum(['director', 'accountant', 'secretary', 'teacher', 'parent'], {
  message: 'Choisissez un rôle.',
})

const baseUtilisateur = {
  full_name: z.string().trim().min(1, 'Le nom complet est requis.').max(200, '200 caractères maximum.'),
  email: z
    .string()
    .trim()
    .max(255, '255 caractères maximum.')
    .email('Adresse e-mail invalide.')
    .optional()
    .or(z.literal('')),
  phone: z.string().trim().max(30, '30 caractères maximum.').optional().or(z.literal('')),
  role: roleUtilisateur,
}

function avecIdentifiant(schema) {
  return schema.refine((valeurs) => Boolean(valeurs.email?.trim() || valeurs.phone?.trim()), {
    message: 'Un e-mail ou un numéro de téléphone est requis.',
    path: ['email'],
  })
}

/** Création : mot de passe obligatoire. */
export const schemaUtilisateur = avecIdentifiant(
  z.object({
    ...baseUtilisateur,
    password: z.string().min(8, 'Le mot de passe doit contenir au moins 8 caractères.').max(200),
  }),
)

/** Modification : mot de passe optionnel (vide = inchangé), statut actif modifiable. */
export const schemaUtilisateurEdition = avecIdentifiant(
  z.object({
    ...baseUtilisateur,
    password: z
      .string()
      .max(200)
      .optional()
      .or(z.literal(''))
      .refine((valeur) => !valeur || valeur.length >= 8, {
        message: 'Le mot de passe doit contenir au moins 8 caractères.',
      }),
    is_active: z.boolean(),
  }),
)

/** Variables disponibles dans les modèles de relance (affichées en aide). */
export const VARIABLES_MODELE_RELANCE = [
  '{nom_parent}',
  '{nom_eleve}',
  '{montant}',
  '{echeance}',
  '{ecole}',
]

export const schemaModeleRelance = z.object({
  name: z.string().trim().min(1, 'Le nom du modèle est requis.').max(200, '200 caractères maximum.'),
  body: z.string().trim().min(1, 'Le message est requis.').max(2000, '2000 caractères maximum.'),
})
