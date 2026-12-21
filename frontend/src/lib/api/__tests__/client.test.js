import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { ApiClientError, request, setAccessToken } from '../client.js'

function json(data, status = 200) {
  return new Response(JSON.stringify(data), { status, headers: { 'Content-Type': 'application/json' } })
}

describe('client API', () => {
  beforeEach(() => {
    setAccessToken('access-initial')
  })

  afterEach(() => {
    setAccessToken(null)
    vi.unstubAllGlobals()
  })

  it('ajoute le jeton et les identifiants à la requête', async () => {
    const fetchMock = vi.fn().mockResolvedValue(json({ items: [], total: 0, page: 1, page_size: 50 }))
    vi.stubGlobal('fetch', fetchMock)

    const resultat = await request('/students')

    expect(resultat.total).toBe(0)
    expect(fetchMock).toHaveBeenCalledTimes(1)
    const options = fetchMock.mock.calls[0][1]
    expect(options.credentials).toBe('include')
    expect(options.headers.Authorization).toBe('Bearer access-initial')
  })

  it('rafraîchit le jeton puis rejoue la requête après un 401', async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(json({ error: { code: 'AUTHENTICATION_REQUIRED', message: 'expiré' } }, 401))
      .mockResolvedValueOnce(json({ access_token: 'access-nouveau', token_type: 'bearer', expires_in: 900 }))
      .mockResolvedValueOnce(json({ id: 'uuid' }))
    vi.stubGlobal('fetch', fetchMock)

    const resultat = await request('/me')

    expect(resultat.id).toBe('uuid')
    expect(fetchMock).toHaveBeenCalledTimes(3)
    expect(fetchMock.mock.calls[1][0]).toContain('/auth/refresh')
    expect(fetchMock.mock.calls[2][1].headers.Authorization).toBe('Bearer access-nouveau')
  })

  it('expose le code d’erreur de l’API', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(json({ error: { code: 'FORBIDDEN', message: 'Refusé' } }, 403)),
    )

    await expect(request('/school')).rejects.toMatchObject({
      name: 'ApiClientError',
      status: 403,
      code: 'FORBIDDEN',
    })
    expect(new ApiClientError(400, 'X', 'Y')).toBeInstanceOf(Error)
  })
})
