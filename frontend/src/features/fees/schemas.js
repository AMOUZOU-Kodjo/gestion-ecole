import { z } from 'zod'

export const schemaTypeFrais = z.object({
  name: z.string().trim().min(1, 'Le nom est obligatoire.').max(120, 'Le nom est trop long.'),
  code: z
    .string()
    .trim()
    .min(1, 'Le code est obligatoire.')
    .max(30, 'Le code est trop long.')
    .transform((valeur) => valeur.toUpperCase()),
})

const schemaLigneBareme = z.object({
  rank: z.coerce.number().int().min(0, 'Le rang doit être positif.'),
  due_date: z.string().min(1, "La date d'échéance est obligatoire."),
  amount: z.coerce.number().int().min(0, 'Le montant doit être positif ou nul.'),
})

export const schemaBareme = z.object({
  academic_year_id: z.string().min(1, "L'année scolaire est obligatoire."),
  level_id: z.string().min(1, 'Le niveau est obligatoire.'),
  fee_type_id: z.string().min(1, 'Le type de frais est obligatoire.'),
  total_amount: z.coerce.number().int().min(0, 'Le montant total doit être positif ou nul.'),
  lines: z.array(schemaLigneBareme).min(1, 'Ajoutez au moins une tranche.'),
})
