import { useQuery } from '@tanstack/react-query'
import { useAuth } from '../../../app/auth-context.js'
import { api } from '../../../lib/api/client.js'
import { formatDateFr } from '../../../lib/format.js'
import { Card } from '../../../components/ui/Card.jsx'
import { PageHeader } from '../../../components/layout/PageHeader.jsx'
import { Badge } from '../../../components/ui/Badge.jsx'

const ROLES = {
  super_admin: 'Super-administrateur',
  director: 'Directeur',
  accountant: 'Comptable',
  secretary: 'Secrétaire',
  teacher: 'Enseignant',
  parent: 'Parent',
}

export function ProfilePage() {
  const { utilisateur } = useAuth()
  const { data: ecole } = useQuery({
    queryKey: ['school', utilisateur?.school_id],
    queryFn: () => api.get('/school'),
    enabled: Boolean(utilisateur?.school_id),
  })

  const lignes = [
    ['Nom complet', utilisateur?.full_name],
    ['Rôle', ROLES[utilisateur?.role] || utilisateur?.role],
    ['E-mail', utilisateur?.email],
    ['Téléphone', utilisateur?.phone],
    ['École', ecole?.name],
    ['Membre depuis', formatDateFr(utilisateur?.created_at)],
  ]

  return (
    <>
      <PageHeader title="Mon profil" subtitle="Informations Attachées à votre compte" />
      <Card>
        <dl className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          {lignes.map(([libelle, valeur]) => (
            <div key={libelle} className="border-b border-border pb-3 last:border-0">
              <dt className="text-sm font-semibold text-text-muted">{libelle}</dt>
              <dd className="mt-1 break-words text-base font-semibold text-text">{valeur || '—'}</dd>
            </div>
          ))}
        </dl>
        <div className="mt-4 flex items-center gap-2">
          <Badge tone={utilisateur?.is_active ? 'success' : 'danger'}>
            {utilisateur?.is_active ? 'Compte actif' : 'Compte inactif'}
          </Badge>
        </div>
      </Card>
    </>
  )
}
