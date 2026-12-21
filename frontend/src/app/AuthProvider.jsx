import { useCallback, useEffect, useMemo, useState } from 'react'
import { api, refreshAccessToken, setAccessToken } from '../lib/api/client.js'
import { AuthContext } from './auth-context.js'

/** @param {{children: React.ReactNode}} props */
export function AuthProvider({ children }) {
  const [utilisateur, setUtilisateur] = useState(null)
  const [statut, setStatut] = useState('loading')

  const chargerProfil = useCallback(async () => {
    try {
      const profil = await api.get('/me')
      setUtilisateur(profil)
      setStatut('authenticated')
    } catch {
      setUtilisateur(null)
      setStatut('anonymous')
    }
  }, [])

  useEffect(() => {
    let actif = true
    const restaurer = async () => {
      try {
        await refreshAccessToken()
      } catch {
        // Pas de session : l'utilisateur reste sur l'écran de connexion.
      }
      if (actif) await chargerProfil()
    }
    restaurer()
    return () => {
      actif = false
    }
  }, [chargerProfil])

  useEffect(() => {
    const surExpiration = () => {
      setUtilisateur(null)
      setStatut('anonymous')
    }
    window.addEventListener('auth:expired', surExpiration)
    return () => window.removeEventListener('auth:expired', surExpiration)
  }, [])

  const connecter = useCallback(
    async (identifiant, motDePasse) => {
      const reponse = await api.post(
        '/auth/login',
        { identifier: identifiant, password: motDePasse },
        { skipAuth: true, skipRefresh: true },
      )
      setAccessToken(reponse.access_token)
      await chargerProfil()
    },
    [chargerProfil],
  )

  const connecterDemoInstantanee = useCallback(async (role = 'director') => {
    const reponse = await api.post(`/public/demo-instant?role=${encodeURIComponent(role)}`, {}, { skipAuth: true, skipRefresh: true })
    setAccessToken(reponse.access_token)
    await chargerProfil()
  }, [chargerProfil])

  const deconnecter = useCallback(async () => {
    try {
      await api.post('/auth/logout', {}, { skipRefresh: true })
    } catch {
      // La déconnexion locale doit toujours aboutir, même si le réseau échoue.
    } finally {
      setAccessToken(null)
      setUtilisateur(null)
      setStatut('anonymous')
    }
  }, [])

  const valeur = useMemo(
    () => ({ utilisateur, statut, connecter, connecterDemoInstantanee, deconnecter }),
    [utilisateur, statut, connecter, connecterDemoInstantanee, deconnecter],
  )

  return <AuthContext.Provider value={valeur}>{children}</AuthContext.Provider>
}
