import { Link } from 'react-router-dom'
import { AlertIcon } from '../../../components/ui/icons.js'
import { Button } from '../../../components/ui/Button.jsx'
import { Card } from '../../../components/ui/Card.jsx'
import { PageHeader } from '../../../components/layout/PageHeader.jsx'

export function AccessDeniedPage() {
  return (
    <>
      <PageHeader title="Accès refusé" subtitle="Votre rôle ne permet pas d'ouvrir cette page." />
      <Card>
        <div className="flex flex-col items-center gap-3 py-6 text-center">
          <AlertIcon size={40} strokeWidth={1.75} className="text-danger" aria-hidden="true" />
          <p className="max-w-lg text-base text-text-muted">
            Cette section est réservée à certains rôles. Vous pouvez revenir à votre espace ou consulter votre profil.
          </p>
          <div className="flex flex-wrap justify-center gap-2">
            <Link to="/tableau-de-bord">
              <Button>Mon espace</Button>
            </Link>
            <Link to="/profil">
              <Button variant="secondary">Mon profil</Button>
            </Link>
          </div>
        </div>
      </Card>
    </>
  )
}
