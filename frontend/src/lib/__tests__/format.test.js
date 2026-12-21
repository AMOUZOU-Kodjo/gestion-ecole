import { describe, expect, it } from 'vitest'
import { formatDateFr, formatFcfa, normalizeTogoPhone } from '../format.js'

describe('formatage', () => {
  it('affiche les montants en FCFA sans décimale', () => {
    expect(formatFcfa(125000)).toBe('125\u202f000\u202fFCFA')
    expect(formatFcfa(null)).toBe('—')
  })

  it('affiche les dates sans décalage de fuseau', () => {
    expect(formatDateFr('2026-12-20')).toBe('20/12/2026')
    expect(formatDateFr(null)).toBe('—')
  })

  it('normalise les numéros togolais', () => {
    expect(normalizeTogoPhone('90 00 00 00')).toBe('22890000000')
    expect(normalizeTogoPhone('+228 90 00 00 00')).toBe('22890000000')
    expect(() => normalizeTogoPhone('123')).toThrow()
  })
})
