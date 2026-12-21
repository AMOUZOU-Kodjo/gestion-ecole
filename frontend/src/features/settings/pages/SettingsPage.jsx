import { useState } from 'react'
import { useAuth } from '../../../app/auth-context.js'
import { Card } from '../../../components/ui/Card.jsx'
import { EmptyState } from '../../../components/ui/EmptyState.jsx'
import { PageHeader } from '../../../components/ui/PageHeader.jsx'
import { SettingsIcon } from '../../../components/ui/icons.js'
import { peut } from '../../../lib/permissions.js'
import { ReminderTemplatesSection } from '../components/ReminderTemplatesSection.jsx'
import { SchoolProfileForm } from '../components/SchoolProfileForm.jsx'
import { UsersSection } from '../components/UsersSection.jsx'

const ONGLETS = [
  { id: 'ecole', label: 'École' },
  { id: 'utilisateurs', label: 'Utilisateurs' },
  { id: 'modeles', label: 'Modèles de messages' },
]

/** Paramètres de l'école (réservés au directeur). */
export function SettingsPage() {
  const { utilisateur } = useAuth()
  const [onglet, setOnglet] = useState('ecole')
  const autorise = peut(utilisateur, 'manageSettings')

  if (!autorise) {
    return (
      <div className="space-y-4">
        <PageHeader title="Paramètres" subtitle="Configuration de l’école." />
        <Card>
          <EmptyState
            icon={SettingsIcon}
            title="Accès réservé"
            description="Seul le directeur peut accéder aux paramètres de l’école."
          />
        </Card>
      </div>
    )
  }

  return (
    <div className="space-y-4">
      <PageHeader title="Paramètres" subtitle="Gérez le profil de l’école, les comptes et les modèles de messages." />

      <div role="tablist" aria-label="Sections des paramètres" className="flex flex-wrap gap-2">
        {ONGLETS.map((item) => {
          const actif = onglet === item.id
          return (
            <button
              key={item.id}
              type="button"
              role="tab"
              aria-selected={actif}
              aria-controls={`panel-${item.id}`}
              id={`tab-${item.id}`}
              className={`btn min-h-11 ${actif ? 'btn-primary' : 'border-border bg-surface text-text hover:bg-primary-soft'}`}
              onClick={() => setOnglet(item.id)}
            >
              {item.label}
            </button>
          )
        })}
      </div>

      <div role="tabpanel" id={`panel-${onglet}`} aria-labelledby={`tab-${onglet}`}>
        {onglet === 'ecole' ? <SchoolProfileForm /> : null}
        {onglet === 'utilisateurs' ? <UsersSection /> : null}
        {onglet === 'modeles' ? <ReminderTemplatesSection /> : null}
      </div>
    </div>
  )
}
