import { z } from 'zod'

/** Zod attend une chaîne ; les IDs vides du formulaire sont normalisés en undefined. */
const uuidOptionnel = z.preprocess((valeur) => (valeur === '' ? undefined : valeur), z.string().uuid().optional())
const entierOptionnel = (message) =>
  z.preprocess(
    (valeur) => (valeur === '' || valeur === null || valeur === undefined ? undefined : Number(valeur)),
    z.number({ invalid_type_error: message }).int().positive(message).optional(),
  )

/**
 * Préparation de relances (individuelle ou groupée).
 * Aucune règle métier n'est réinventée : on valide la forme attendue par l'API.
 */
export const schemaPreparationRelance = z
  .object({
    student_ids: z.array(z.string().uuid()).optional(),
    template_id: uuidOptionnel,
    body: z.string().max(2000, 'Le message est trop long.').optional().or(z.literal('')),
    channel: z.enum(['whatsapp', 'sms'], { required_error: 'Choisissez un canal.' }),
    academic_year_id: uuidOptionnel,
    classroom_id: uuidOptionnel,
    level_id: uuidOptionnel,
    min_days_late: z.preprocess(
      (valeur) => (valeur === '' || valeur === null || valeur === undefined ? 0 : Number(valeur)),
      z.number({ invalid_type_error: 'Nombre de jours invalide.' }).int().min(0, 'Le nombre de jours ne peut pas être négatif.'),
    ),
    min_amount: entierOptionnel('Le montant minimum doit être un entier positif.'),
    max_amount: entierOptionnel('Le montant maximum doit être un entier positif.'),
    limit: z.preprocess(
      (valeur) => (valeur === '' || valeur === null || valeur === undefined ? 200 : Number(valeur)),
      z.number({ invalid_type_error: 'Limite invalide.' }).int().min(1, 'La limite doit être au moins 1.').max(500, 'La limite ne peut pas dépasser 500.'),
    ),
  })
  .superRefine((valeurs, ctx) => {
    if (valeurs.min_amount !== undefined && valeurs.max_amount !== undefined && valeurs.min_amount > valeurs.max_amount) {
      ctx.addIssue({ code: z.ZodIssueCode.custom, path: ['max_amount'], message: 'Le montant maximum doit être supérieur ou égal au minimum.' })
    }
    if (valeurs.body === '') valeurs.body = undefined
  })

/** Promesse de paiement (création / modification). */
export const schemaPromesse = z.object({
  student_id: z.string({ required_error: "L'élève est obligatoire." }).uuid('Élève invalide.'),
  promised_date: z.string().min(1, 'La date promise est obligatoire.'),
  amount: z.preprocess(
    (valeur) => (valeur === '' || valeur === null || valeur === undefined ? undefined : Number(valeur)),
    z.number({ required_error: 'Le montant est obligatoire.', invalid_type_error: 'Montant invalide.' }).int().gt(0, 'Le montant doit être supérieur à 0.'),
  ),
  note: z.string().max(500, 'La note est trop longue.').optional().or(z.literal('')),
})
