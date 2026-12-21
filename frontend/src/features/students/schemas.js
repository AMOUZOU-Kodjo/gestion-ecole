import { z } from 'zod'

const statutEleve = z.enum(['enrolled', 'transferred', 'dropped'])

export const schemaEleve = z.object({
  last_name: z.string().trim().min(1, 'Le nom est obligatoire.').max(120, 'Le nom est trop long.'),
  first_name: z.string().trim().min(1, 'Le prénom est obligatoire.').max(120, 'Le prénom est trop long.'),
  birth_date: z
    .string()
    .optional()
    .or(z.literal(''))
    .transform((valeur) => valeur || undefined),
  sex: z
    .string()
    .max(10, 'La valeur est trop longue.')
    .optional()
    .or(z.literal(''))
    .transform((valeur) => valeur || undefined),
  academic_year_id: z.string().min(1, "L'année scolaire est obligatoire."),
  classroom_id: z.string().min(1, 'La classe est obligatoire.'),
  status: statutEleve.default('enrolled'),
})

export const schemaModificationEleve = z.object({
  last_name: z.string().trim().min(1, 'Le nom est obligatoire.').max(120, 'Le nom est trop long.'),
  first_name: z.string().trim().min(1, 'Le prénom est obligatoire.').max(120, 'Le prénom est trop long.'),
  birth_date: z
    .string()
    .optional()
    .or(z.literal(''))
    .transform((valeur) => valeur || null),
  sex: z
    .string()
    .max(10, 'La valeur est trop longue.')
    .optional()
    .or(z.literal(''))
    .transform((valeur) => valeur || null),
  status: statutEleve,
  archive: z.boolean().default(false),
})
