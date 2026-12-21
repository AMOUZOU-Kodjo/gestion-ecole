import { describe, expect, it } from 'vitest'
import { hasAnyRole, peut } from '../permissions.js'

describe('permissions d’interface', () => {
  it('reflète les rôles autorisés par le backend', () => {
    expect(peut({ role: 'secretary' }, 'manageStudents')).toBe(true)
    expect(peut({ role: 'accountant' }, 'manageStudents')).toBe(false)
    expect(peut({ role: 'director' }, 'manageSettings')).toBe(true)
    expect(peut({ role: 'teacher' }, 'readFollowup')).toBe(false)
    expect(hasAnyRole({ role: 'parent' }, ['parent'])).toBe(true)
  })

  it('refuse un utilisateur absent', () => {
    expect(peut(null, 'collect')).toBe(false)
  })
})
