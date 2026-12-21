import { Link } from 'react-router-dom'
import { UserIcon } from '../components/ui/icons.js'
import { Button } from '../components/ui/Button.jsx'
import { Card } from '../components/ui/Card.jsx'
import { PageHeader } from '../components/layout/PageHeader.jsx'

/** Espace d'attente pour les rôles non autorisés aux données financières (D028). */
export function HomePage() {
  return (
    <>
      <PageHeader title="Bienvenue" subtitle="Votre espace est limité dans cette première phase." />
      <Card>
        <div className="flex flex-col items-start gap-3 py-4 sm:flex-row sm:items-center sm:justify-between">
          <p className="max-w-2xl text-base text-text-muted">
            La consultation des impayés, des relances et du tableau de bord est réservée à la direction, au service
            comptable et au secrétariat. Vos informations de compte restent accessibles ci-dessous.
          </p>
          <Link to="/profil">
            <Button icon={UserIcon}>Voir mon profil</Button>
          </Link>
        </div>
      </Card>
    </>
  )
}
