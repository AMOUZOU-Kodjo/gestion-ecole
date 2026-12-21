import { useEffect } from 'react'
import { Outlet, useLocation, useNavigate } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { useAuth } from '../../app/auth-context.js'
import { useToast } from '../../app/toast-context.js'
import { useDisclosure } from '../../hooks/useDisclosure.js'
import { useLocalStorage } from '../../hooks/useLocalStorage.js'
import { useMediaQuery } from '../../hooks/useMediaQuery.js'
import { api } from '../../lib/api/client.js'
import { navigationPour } from '../../config/navigation.js'
import { Sidebar } from './Sidebar.jsx'
import { Topbar } from './Topbar.jsx'

export function AppShell() {
  const { utilisateur, deconnecter } = useAuth()
  const { notify } = useToast()
  const { estOuvert, ouvrir, fermer } = useDisclosure(false)
  const grandEcran = useMediaQuery('(min-width: 1024px)')
  const [reduit, setReduit] = useLocalStorage(`sidebar-reduite:${utilisateur?.id || 'anonyme'}`, false)
  const emplacement = useLocation()
  const navigate = useNavigate()

  const { data: ecole } = useQuery({
    queryKey: ['school', utilisateur?.school_id],
    queryFn: () => api.get('/school'),
    enabled: Boolean(utilisateur?.school_id),
  })

  const entrees = navigationPour(utilisateur)

  useEffect(() => fermer(), [emplacement.pathname, fermer])

  useEffect(() => {
    if (grandEcran || !estOuvert) return undefined
    const ancienOverflow = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    return () => {
      document.body.style.overflow = ancienOverflow
    }
  }, [grandEcran, estOuvert])

  useEffect(() => {
    if (!grandEcran) return undefined
    const surTouche = (evenement) => {
      if (evenement.key === 'Escape') fermer()
    }
    document.addEventListener('keydown', surTouche)
    return () => document.removeEventListener('keydown', surTouche)
  }, [grandEcran, fermer])

  const seDeconnecter = async () => {
    await deconnecter()
    notify('info', 'Vous êtes déconnecté.')
    navigate('/', { replace: true })
  }

  return (
    <div className="min-h-screen bg-bg">
      <Sidebar
        ouvert={estOuvert}
        reduit={Boolean(reduit)}
        entrees={entrees}
        onClose={fermer}
        onToggleReduit={() => setReduit(!reduit)}
        grandEcran={grandEcran}
      />
      <div className={`min-h-screen transition-[padding] ${grandEcran ? (reduit ? 'lg:pl-20' : 'lg:pl-64') : ''}`}>
        <Topbar
          menuOuvert={estOuvert}
          onOpenMenu={ouvrir}
          utilisateur={utilisateur}
          nomEcole={ecole?.name}
          onLogout={seDeconnecter}
        />
        <main className="mx-auto w-full max-w-7xl px-4 py-5 sm:px-6 sm:py-7">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
