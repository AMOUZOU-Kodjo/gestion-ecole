import { z } from 'zod'

const montantEntier = (message) =>
  z
    .number({ invalid_type_error: message, required_error: message })
    .int('Le montant doit être un nombre entier.')
    .min(0, 'Le montant ne peut pas être négatif.')

export const schemaPaiement = z
  .object({
    enrollment_id: z.string().min(1, "L'inscription est obligatoire."),
    amount: z
      .number({ invalid_type_error: 'Le montant est obligatoire.', required_error: 'Le montant est obligatoire.' })
      .int('Le montant doit être un nombre entier.')
      .gt(0, 'Le montant doit être supérieur à 0.'),
    method: z.enum(['cash', 'mobile_money', 'bank', 'cheque'], {
      required_error: 'Le moyen de paiement est obligatoire.',
      invalid_type_error: 'Le moyen de paiement est obligatoire.',
    }),
    reference: z.string().trim().max(120, 'La référence est trop longue.').optional().or(z.literal('')),
    paid_at: z.string().optional().or(z.literal('')),
    payer_name: z
      .string({ required_error: 'Le nom du payeur est obligatoire.' })
      .trim()
      .min(1, 'Le nom du payeur est obligatoire.')
      .max(120, 'Le nom du payeur est trop long.'),
    allow_advance: z.boolean().default(false),
  })
  .superRefine((valeurs, ctx) => {
    if (valeurs.method === 'mobile_money' && !valeurs.reference?.trim()) {
      ctx.addIssue({
        code: z.ZodIssueCode.custom,
        path: ['reference'],
        message: 'La référence est obligatoire pour un paiement mobile money.',
      })
    }
  })

export const schemaCloture = z.object({
  closing_date: z.string().min(1, 'La date est obligatoire.'),
  counted_cash: montantEntier('Le montant espèces est obligatoire.'),
  counted_mobile_money: montantEntier('Le montant mobile money est obligatoire.'),
  counted_bank: montantEntier('Le montant banque est obligatoire.'),
  counted_cheque: montantEntier('Le montant chèque est obligatoire.'),
})

export const schemaDemandeAnnulation = z.object({
  reason: z
    .string({ required_error: 'Le motif est obligatoire.' })
    .trim()
    .min(1, "Le motif de l'annulation est obligatoire.")
    .max(500, 'Le motif est trop long.'),
})


export const METHODES_PAIEMENT = [
  { value: 'cash', label: 'Espèces' },
  { value: 'mobile_money', label: 'Mobile money' },
  { value: 'bank', label: 'Banque' },
  { value: 'cheque', label: 'Chèque' },
]

export const schemaMouvementCaisse = z.object({
  direction: z.enum(['in', 'out'], { required_error: 'Le sens est obligatoire.' }),
  amount: z
    .number({ invalid_type_error: 'Le montant est obligatoire.', required_error: 'Le montant est obligatoire.' })
    .int('Le montant doit être un nombre entier.')
    .gt(0, 'Le montant doit être supérieur à 0.'),
  category: z.string({ required_error: 'La catégorie est obligatoire.' }).trim().min(1, 'La catégorie est obligatoire.').max(120),
  reason: z.string({ required_error: 'Le motif est obligatoire.' }).trim().min(1, 'Le motif est obligatoire.').max(300),
  happened_at: z.string().optional().or(z.literal('')),
  payment_id: z.string().trim().optional().or(z.literal('')),
  note: z.string().trim().max(500).optional().or(z.literal('')),
})

