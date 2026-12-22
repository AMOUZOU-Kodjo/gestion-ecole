import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { describe, expect, it } from 'vitest'
import { SiteFooter } from '../SiteFooter.jsx'

describe('SiteFooter', () => {
  it('expose tous les liens publics et légaux sans soulignement', () => {
    render(
      <MemoryRouter>
        <SiteFooter />
      </MemoryRouter>,
    )

    const liens = screen.getAllByRole('link')
    const destinations = liens.map((lien) => lien.getAttribute('href'))
    for (const chemin of [
      '/',
      '/demo',
      '/inscription-demo',
      '/connexion',
      '/reinitialisation',
      '/demo?role=director',
      '/demo?role=accountant',
      '/demo?role=secretary',
      '/demo?role=teacher',
      '/demo?role=parent',
      '/demo?role=student',
      '/mentions-legales',
      '/confidentialite',
      '/cgu',
      '/cookies',
    ]) {
      expect(destinations).toContain(chemin)
    }

    for (const lien of liens) {
      expect(lien.className).toContain('no-underline')
      expect(lien.className).not.toMatch(/(^|\s)underline(\s|$)/)
    }
  })
})
