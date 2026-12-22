import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Button } from '../../../components/ui/Button.jsx'
import { Card } from '../../../components/ui/Card.jsx'
import { Input } from '../../../components/ui/Input.jsx'
import { PageHeader } from '../../../components/ui/PageHeader.jsx'
import { useToast } from '../../../app/toast-context.js'
import { messageErreur } from '../../../lib/api/erreur.js'
import { envoyerMessage, listerConfigMessages, listerMessages, enregistrerConfigMessage } from '../api.js'
import { useAuth } from '../../../app/auth-context.js'

export function MessagesPage() {
  const { notify } = useToast()
  const { utilisateur } = useAuth()
  const qc = useQueryClient()
  const isDirector = utilisateur?.role === 'director'
  const [form, setForm] = useState({ recipient_name: '', recipient_phone: '', channel: 'sms', body: '', student_id: '' })
  const [cfg, setCfg] = useState({ channel: 'sms', provider: '', api_url: '', api_key: '', sender: '', is_active: true })

  const messages = useQuery({ queryKey: ['messages'], queryFn: () => listerMessages({ page: 1, page_size: 50 }) })
  const configs = useQuery({ queryKey: ['message-configs'], queryFn: listerConfigMessages, enabled: isDirector })

  const send = useMutation({
    mutationFn: (payload) => envoyerMessage(payload),
    onSuccess: (data) => { notify('success', data.status === 'not_configured' ? 'Message historisé (provider non configuré).' : 'Message envoyé.'); qc.invalidateQueries({ queryKey: ['messages'] }) },
    onError: (e) => notify('error', messageErreur(e)),
  })
  const saveCfg = useMutation({
    mutationFn: (payload) => enregistrerConfigMessage(payload),
    onSuccess: () => { notify('success', 'Configuration enregistrée.'); qc.invalidateQueries({ queryKey: ['message-configs'] }) },
    onError: (e) => notify('error', messageErreur(e)),
  })

  return (
    <div className="space-y-6">
      <PageHeader title="Messages" subtitle="Envoyer un SMS/WhatsApp et consulter l'historique. Sans provider configuré, le message est historisé." />

      <Card title="Envoyer un message">
        <form className="grid gap-3 sm:grid-cols-2" onSubmit={(e)=>{e.preventDefault(); send.mutate({ ...form, student_id: form.student_id || null, recipient_name: form.recipient_name || null })}}>
          <Input placeholder="Nom destinataire (optionnel)" value={form.recipient_name} onChange={(e)=>setForm(v=>({...v, recipient_name:e.target.value}))} />
          <Input placeholder="Téléphone (+228...)" value={form.recipient_phone} onChange={(e)=>setForm(v=>({...v, recipient_phone:e.target.value}))} required />
          <select className="w-full rounded-field border border-border bg-surface px-3 py-2 text-sm" value={form.channel} onChange={(e)=>setForm(v=>({...v, channel:e.target.value}))}>
            <option value="sms">SMS</option>
            <option value="whatsapp">WhatsApp</option>
          </select>
          <Input placeholder="ID élève (optionnel)" value={form.student_id} onChange={(e)=>setForm(v=>({...v, student_id:e.target.value}))} />
          <div className="sm:col-span-2">
            <Input placeholder="Message" value={form.body} onChange={(e)=>setForm(v=>({...v, body:e.target.value}))} required />
          </div>
          <div><Button type="submit" loading={send.isPending}>Envoyer / historiser</Button></div>
        </form>
      </Card>

      {isDirector && (
        <Card title="Configuration provider (générique)">
          <form className="grid gap-3 sm:grid-cols-2" onSubmit={(e)=>{e.preventDefault(); saveCfg.mutate({ ...cfg, api_url: cfg.api_url || null, api_key: cfg.api_key || null, sender: cfg.sender || null })}}>
            <select className="w-full rounded-field border border-border bg-surface px-3 py-2 text-sm" value={cfg.channel} onChange={(e)=>setCfg(v=>({...v, channel:e.target.value}))}>
              <option value="sms">SMS</option>
              <option value="whatsapp">WhatsApp</option>
            </select>
            <Input placeholder="Provider (nom)" value={cfg.provider} onChange={(e)=>setCfg(v=>({...v, provider:e.target.value}))} required />
            <Input placeholder="URL API (optionnel)" value={cfg.api_url} onChange={(e)=>setCfg(v=>({...v, api_url:e.target.value}))} />
            <Input placeholder="Clé API (optionnel)" value={cfg.api_key} onChange={(e)=>setCfg(v=>({...v, api_key:e.target.value}))} />
            <Input placeholder="Expéditeur (optionnel)" value={cfg.sender} onChange={(e)=>setCfg(v=>({...v, sender:e.target.value}))} />
            <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={cfg.is_active} onChange={(e)=>setCfg(v=>({...v, is_active:e.target.checked}))} /> Actif</label>
            <div><Button type="submit" loading={saveCfg.isPending}>Enregistrer la config</Button></div>
          </form>
          <ul className="mt-3 text-sm text-text-muted space-y-1">
            {(configs.data || []).map((c) => <li key={c.id}>{c.channel} — {c.provider} — {c.is_active ? 'actif' : 'inactif'}</li>)}
          </ul>
        </Card>
      )}

      <Card title="Historique">
        <ul className="space-y-2 text-sm">
          {(messages.data?.items || []).map((m) => (
            <li key={m.id} className="rounded-md border border-border p-3">
              <p className="text-xs text-text-muted">{new Date(m.created_at).toLocaleString('fr-FR')} · {m.channel} · {m.status}</p>
              <p className="font-medium">{m.recipient_name || m.recipient_phone} ({m.recipient_phone})</p>
              <p>{m.body}</p>
              {m.error ? <p className="text-xs text-danger">{m.error}</p> : null}
            </li>
          ))}
          {!(messages.data?.items || []).length && <li className="text-text-muted">Aucun message.</li>}
        </ul>
      </Card>
    </div>
  )
}
