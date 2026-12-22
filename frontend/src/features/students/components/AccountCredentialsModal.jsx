import { useState } from 'react'
import { Button } from '../../../components/ui/Button.jsx'
import { Modal } from '../../../components/ui/Modal.jsx'

/**
 * Affiche une seule fois les identifiants générés automatiquement.
 * @param {{
 *   open: boolean,
 *   onClose: () => void,
 *   accounts: Array<{ name?: string, username: string, password: string }>,
 * }} props
 */
export function AccountCredentialsModal({ open, onClose, accounts = [] }) {
  const [copie, setCopie] = useState(false)
  if (!accounts.length) return null

  const texte = accounts
    .map((c) => `${c.name ? `${c.name} — ` : ''}${c.username} / ${c.password}`)
    .join('\n')

  const copier = async () => {
    try {
      await navigator.clipboard.writeText(texte)
      setCopie(true)
    } catch {
      setCopie(false)
    }
  }

  return (
    <Modal
      open={open}
      onClose={() => {
        setCopie(false)
        onClose()
      }}
      title={`Identifiants générés (${accounts.length})`}
      size="lg"
      footer={
        <>
          <Button variant="secondary" onClick={copier}>
            {copie ? 'Copié' : 'Tout copier'}
          </Button>
          <Button onClick={onClose}>J’ai noté les identifiants</Button>
        </>
      }
    >
      <p className="mb-3 text-sm text-text-muted">
        Ces identifiants ne seront plus affichés après fermeture. Conservez-les pour les remettre aux
        personnes concernées.
      </p>
      <div className="max-h-80 space-y-2 overflow-y-auto">
        {accounts.map((compte, index) => (
          <div key={`${compte.username}-${index}`} className="rounded-lg border border-border bg-primary-soft p-3 text-sm">
            {compte.name ? <p className="font-semibold text-text">{compte.name}</p> : null}
            <p className="text-text">
              Identifiant : <span className="font-mono font-semibold">{compte.username}</span>
            </p>
            <p className="text-text">
              Mot de passe : <span className="font-mono font-semibold">{compte.password}</span>
            </p>
          </div>
        ))}
      </div>
    </Modal>
  )
}
