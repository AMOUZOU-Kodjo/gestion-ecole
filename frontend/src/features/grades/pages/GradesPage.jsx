import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Card } from '../../../components/ui/Card.jsx'
import { Button } from '../../../components/ui/Button.jsx'
import { Input } from '../../../components/ui/Input.jsx'
import { PageHeader } from '../../../components/ui/PageHeader.jsx'
import { useToast } from '../../../app/toast-context.js'
import { listerMatieres, creerMatiere, enregistrerNote, listerPresences, enregistrerPresence, lireBulletin, telechargerBulletinPdf } from '../api.js'
import { messageErreur } from '../../../lib/api/erreur.js'

export function GradesPage() {
  const { notify } = useToast()
  const qc = useQueryClient()
  const [formSubject, setFormSubject] = useState({ academic_year_id: '', name: '', coefficient: 1, level_id: '', classroom_id: '' })
  const [grade, setGrade] = useState({ term_id: '', student_id: '', subject_id: '', value: '', appreciation: '' })
  const [att, setAtt] = useState({ academic_year_id: '', classroom_id: '', student_id: '', date: '', status: 'absent', note: '' })
  const [report, setReport] = useState({ student_id: '', term_id: '' })
  const [reportData, setReportData] = useState(null)

  const subjects = useQuery({ queryKey: ['subjects'], queryFn: () => listerMatieres({ page: 1, page_size: 200 }) })
  const attendances = useQuery({ queryKey: ['attendances'], queryFn: () => listerPresences({ page: 1, page_size: 50 }) })

  const createSubject = useMutation({
    mutationFn: (payload) => creerMatiere(payload),
    onSuccess: () => { notify('success', 'Matière créée.'); qc.invalidateQueries({ queryKey: ['subjects'] }) },
    onError: (e) => notify('error', messageErreur(e)),
  })
  const saveGrade = useMutation({
    mutationFn: (payload) => enregistrerNote(payload),
    onSuccess: () => notify('success', 'Note enregistrée.'),
    onError: (e) => notify('error', messageErreur(e)),
  })
  const saveAttendance = useMutation({
    mutationFn: (payload) => enregistrerPresence(payload),
    onSuccess: () => { notify('success', 'Présence enregistrée.'); qc.invalidateQueries({ queryKey: ['attendances'] }) },
    onError: (e) => notify('error', messageErreur(e)),
  })

  const onSubject = async (e) => {
    e.preventDefault()
    const payload = {
      academic_year_id: formSubject.academic_year_id,
      name: formSubject.name,
      coefficient: Number(formSubject.coefficient || 1),
      level_id: formSubject.level_id || null,
      classroom_id: formSubject.classroom_id || null,
    }
    createSubject.mutate(payload)
  }

  const onGrade = async (e) => {
    e.preventDefault()
    saveGrade.mutate({ term_id: grade.term_id, student_id: grade.student_id, subject_id: grade.subject_id, value: grade.value, appreciation: grade.appreciation || null })
  }

  const onAttendance = async (e) => {
    e.preventDefault()
    saveAttendance.mutate({ ...att, note: att.note || null })
  }

  const chargerBulletin = async () => {
    try {
      const data = await lireBulletin(report.student_id, report.term_id)
      setReportData(data)
    } catch (e) { notify('error', messageErreur(e)) }
  }

  return (
    <div className="space-y-6">
      <PageHeader title="Notes et présences" subtitle="Matières, saisie des notes (/20), bulletin PDF et présences." />

      <Card title="Créer une matière">
        <form className="grid gap-3 sm:grid-cols-2" onSubmit={onSubject}>
          <Input placeholder="ID année scolaire" value={formSubject.academic_year_id} onChange={(e)=>setFormSubject(v=>({...v, academic_year_id:e.target.value}))} required />
          <Input placeholder="Nom (ex: Maths)" value={formSubject.name} onChange={(e)=>setFormSubject(v=>({...v, name:e.target.value}))} required />
          <Input type="number" min="1" max="20" placeholder="Coefficient" value={formSubject.coefficient} onChange={(e)=>setFormSubject(v=>({...v, coefficient:e.target.value}))} required />
          <Input placeholder="ID niveau (ou laisser vide)" value={formSubject.level_id} onChange={(e)=>setFormSubject(v=>({...v, level_id:e.target.value}))} />
          <Input placeholder="ID classe (ou laisser vide)" value={formSubject.classroom_id} onChange={(e)=>setFormSubject(v=>({...v, classroom_id:e.target.value}))} />
          <div><Button type="submit" loading={createSubject.isPending}>Ajouter la matière</Button></div>
        </form>
        <p className="mt-2 text-xs text-text-muted">Renseigner soit un niveau, soit une classe. ({subjects.data?.total ?? 0} matière(s))</p>
      </Card>

      <Card title="Saisir une note (/20)">
        <form className="grid gap-3 sm:grid-cols-2" onSubmit={onGrade}>
          <Input placeholder="ID période (term)" value={grade.term_id} onChange={(e)=>setGrade(v=>({...v, term_id:e.target.value}))} required />
          <Input placeholder="ID élève" value={grade.student_id} onChange={(e)=>setGrade(v=>({...v, student_id:e.target.value}))} required />
          <Input placeholder="ID matière" value={grade.subject_id} onChange={(e)=>setGrade(v=>({...v, subject_id:e.target.value}))} required />
          <Input type="number" min="0" max="20" step="0.01" placeholder="Note /20" value={grade.value} onChange={(e)=>setGrade(v=>({...v, value:e.target.value}))} required />
          <Input placeholder="Appréciation (optionnel)" value={grade.appreciation} onChange={(e)=>setGrade(v=>({...v, appreciation:e.target.value}))} />
          <div><Button type="submit" loading={saveGrade.isPending}>Enregistrer la note</Button></div>
        </form>
      </Card>

      <Card title="Bulletin">
        <div className="grid gap-3 sm:grid-cols-2">
          <Input placeholder="ID élève" value={report.student_id} onChange={(e)=>setReport(v=>({...v, student_id:e.target.value}))} />
          <Input placeholder="ID période (term)" value={report.term_id} onChange={(e)=>setReport(v=>({...v, term_id:e.target.value}))} />
        </div>
        <div className="mt-3 flex gap-2">
          <Button variant="secondary" onClick={chargerBulletin}>Voir le bulletin</Button>
          <Button variant="secondary" onClick={() => telechargerBulletinPdf(report.student_id, report.term_id).catch((e)=>notify('error', messageErreur(e)))}>Télécharger PDF</Button>
        </div>
        {reportData && (
          <div className="mt-4 text-sm">
            <p className="font-medium">{reportData.student_name} — {reportData.classroom_name} — {reportData.term_label}</p>
            <p>Moyenne : {reportData.average ?? '-'} / 20 · Rang : {reportData.rank ?? '-'} / {reportData.class_size} · {reportData.general_appreciation || ''}</p>
            <ul className="mt-2 list-disc pl-5">
              {reportData.lines?.map((l) => <li key={l.subject_id}>{l.subject_name} (coef {l.coefficient}) : {l.value ?? '-'} {l.appreciation ? `— ${l.appreciation}` : ''}</li>)}
            </ul>
          </div>
        )}
      </Card>

      <Card title="Présences">
        <form className="grid gap-3 sm:grid-cols-2" onSubmit={onAttendance}>
          <Input placeholder="ID année scolaire" value={att.academic_year_id} onChange={(e)=>setAtt(v=>({...v, academic_year_id:e.target.value}))} required />
          <Input placeholder="ID classe" value={att.classroom_id} onChange={(e)=>setAtt(v=>({...v, classroom_id:e.target.value}))} required />
          <Input placeholder="ID élève" value={att.student_id} onChange={(e)=>setAtt(v=>({...v, student_id:e.target.value}))} required />
          <Input type="date" value={att.date} onChange={(e)=>setAtt(v=>({...v, date:e.target.value}))} required />
          <select className="w-full rounded-field border border-border bg-surface px-3 py-2 text-sm" value={att.status} onChange={(e)=>setAtt(v=>({...v, status:e.target.value}))}>
            <option value="absent">Absent</option>
            <option value="late">Retard</option>
            <option value="justified">Justifié</option>
          </select>
          <Input placeholder="Note (optionnel)" value={att.note} onChange={(e)=>setAtt(v=>({...v, note:e.target.value}))} />
          <div><Button type="submit" loading={saveAttendance.isPending}>Enregistrer la présence</Button></div>
        </form>
        <ul className="mt-3 space-y-1 text-sm text-text-muted">
          {(attendances.data?.items || []).slice(0,10).map((a) => <li key={a.id}>{a.date} — élève {a.student_id.slice(0,8)}… — {a.status}</li>)}
        </ul>
      </Card>
    </div>
  )
}
