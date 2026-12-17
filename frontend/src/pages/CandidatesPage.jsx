import React, { useEffect, useState } from 'react'
import { Edit2, Eye, FileUp, Plus, Trash2 } from 'lucide-react'
import { candidatesApi } from '../services/api'
import { AlertBanner, Modal, PageHeader, StatusBadge } from '../components/UI'

const EMPTY_FORM = {
  full_name: '',
  email: '',
  phone: '',
  location: '',
  linkedin_profile: '',
  total_experience: 5,
  target_role: 'Java Developer',
  technical_skills: '',
  work_authorization: 'USC / GC / H1B-C2C',
  relocation_preference: 'Open to Relocate / Remote',
  availability: 'Immediate',
  summary_bio: '',
}

export default function CandidatesPage() {
  const [candidates, setCandidates] = useState([])
  const [modalOpen, setModalOpen] = useState(false)
  const [editingId, setEditingId] = useState(null)
  const [form, setForm] = useState(EMPTY_FORM)
  const [profileCandidate, setProfileCandidate] = useState(null)
  const [candidateResumes, setCandidateResumes] = useState([])
  const [msg, setMsg] = useState(null)

  const load = async () => {
    try {
      setCandidates(await candidatesApi.list())
    } catch (err) {
      setMsg({ type: 'error', text: 'Failed to load candidates' })
    }
  }

  useEffect(() => {
    load()
  }, [])

  const openCreate = () => {
    setEditingId(null)
    setForm(EMPTY_FORM)
    setModalOpen(true)
  }

  const openEdit = (c) => {
    setEditingId(c.id)
    setForm({
      ...c,
      technical_skills: (c.technical_skills || []).join(', '),
    })
    setModalOpen(true)
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    const payload = {
      ...form,
      total_experience: Number(form.total_experience) || 0,
      technical_skills: form.technical_skills
        .split(',')
        .map((s) => s.trim())
        .filter(Boolean),
    }
    try {
      if (editingId) {
        await candidatesApi.update(editingId, payload)
        setMsg({ type: 'success', text: 'Candidate updated.' })
      } else {
        await candidatesApi.create(payload)
        setMsg({ type: 'success', text: 'Candidate added.' })
      }
      setModalOpen(false)
      await load()
    } catch (err) {
      setMsg({ type: 'error', text: err.response?.data?.detail || 'Save failed' })
    }
  }

  const handleDelete = async (id) => {
    if (!window.confirm('Delete this candidate and associated resumes/campaigns?')) return
    try {
      await candidatesApi.remove(id)
      setMsg({ type: 'info', text: 'Candidate deleted.' })
      await load()
    } catch (err) {
      setMsg({ type: 'error', text: 'Delete failed' })
    }
  }

  const handleUploadResume = async (id, file) => {
    if (!file) return
    try {
      await candidatesApi.uploadResume(id, file)
      setMsg({ type: 'success', text: 'Original resume uploaded and parsed.' })
      await load()
      if (profileCandidate?.id === id) {
        setCandidateResumes(await candidatesApi.resumes(id))
      }
    } catch (err) {
      setMsg({ type: 'error', text: err.response?.data?.detail || 'Resume upload failed' })
    }
  }

  const viewProfile = async (c) => {
    setProfileCandidate(c)
    try {
      setCandidateResumes(await candidatesApi.resumes(c.id))
    } catch {
      setCandidateResumes([])
    }
  }

  return (
    <div>
      <PageHeader
        title="Candidates"
        subtitle="Manage multi-candidate C2C profiles, skills, work authorization, and original resumes."
        actions={
          <button onClick={openCreate} className="btn-primary">
            <Plus className="w-4 h-4" /> Add Candidate
          </button>
        }
      />

      {msg && <AlertBanner type={msg.type} message={msg.text} onClose={() => setMsg(null)} />}

      <div className="glass-card overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="bg-[#131922] text-xs uppercase text-slate-400 border-b border-slate-800">
              <tr>
                <th className="px-4 py-3">Candidate</th>
                <th className="px-4 py-3">Target Role</th>
                <th className="px-4 py-3">Exp / Auth</th>
                <th className="px-4 py-3">Skills</th>
                <th className="px-4 py-3">Resume</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {candidates.length === 0 && (
                <tr>
                  <td colSpan={6} className="px-4 py-8 text-center text-slate-500">
                    No candidates yet. Add your first candidate profile.
                  </td>
                </tr>
              )}
              {candidates.map((c) => (
                <tr key={c.id} className="hover:bg-slate-800/30">
                  <td className="px-4 py-3">
                    <div className="font-medium text-white">{c.full_name}</div>
                    <div className="text-xs text-slate-400">{c.email} · {c.location || 'USA'}</div>
                  </td>
                  <td className="px-4 py-3 text-slate-200">{c.target_role}</td>
                  <td className="px-4 py-3">
                    <div className="text-slate-200">{c.total_experience} yrs</div>
                    <div className="text-xs text-slate-400">{c.work_authorization}</div>
                  </td>
                  <td className="px-4 py-3 max-w-xs">
                    <div className="flex flex-wrap gap-1">
                      {(c.technical_skills || []).slice(0, 4).map((s) => (
                        <span key={s} className="px-2 py-0.5 rounded bg-slate-800 text-slate-300 text-xs">{s}</span>
                      ))}
                      {(c.technical_skills || []).length > 4 && (
                        <span className="text-xs text-slate-400">+{c.technical_skills.length - 4}</span>
                      )}
                    </div>
                  </td>
                  <td className="px-4 py-3">
                    <label className="inline-flex items-center gap-1.5 text-xs text-indigo-300 hover:text-indigo-200 cursor-pointer">
                      <FileUp className="w-3.5 h-3.5" />
                      <span>{c.resume_format ? `${c.resume_format.toUpperCase()} uploaded` : 'Upload DOCX/PDF'}</span>
                      <input
                        type="file"
                        accept=".pdf,.docx"
                        className="hidden"
                        onChange={(e) => handleUploadResume(c.id, e.target.files?.[0])}
                      />
                    </label>
                  </td>
                  <td className="px-4 py-3 text-right">
                    <div className="inline-flex items-center gap-1.5">
                      <button onClick={() => viewProfile(c)} className="btn-secondary px-2.5 py-1 text-xs">
                        <Eye className="w-3.5 h-3.5" />
                      </button>
                      <button onClick={() => openEdit(c)} className="btn-secondary px-2.5 py-1 text-xs">
                        <Edit2 className="w-3.5 h-3.5" />
                      </button>
                      <button onClick={() => handleDelete(c.id)} className="btn-danger px-2.5 py-1">
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Add/Edit Modal */}
      <Modal open={modalOpen} onClose={() => setModalOpen(false)} title={editingId ? 'Edit Candidate' : 'Add Candidate'}>
        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs text-slate-400 mb-1">Full Name *</label>
              <input className="input-field" required value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} />
            </div>
            <div>
              <label className="block text-xs text-slate-400 mb-1">Email *</label>
              <input type="email" className="input-field" required value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} />
            </div>
            <div>
              <label className="block text-xs text-slate-400 mb-1">Phone</label>
              <input className="input-field" value={form.phone || ''} onChange={(e) => setForm({ ...form, phone: e.target.value })} />
            </div>
            <div>
              <label className="block text-xs text-slate-400 mb-1">Location</label>
              <input className="input-field" value={form.location || ''} onChange={(e) => setForm({ ...form, location: e.target.value })} />
            </div>
            <div>
              <label className="block text-xs text-slate-400 mb-1">Target Role *</label>
              <input className="input-field" required value={form.target_role} onChange={(e) => setForm({ ...form, target_role: e.target.value })} />
            </div>
            <div>
              <label className="block text-xs text-slate-400 mb-1">Total Experience (years)</label>
              <input type="number" step="0.5" min="0" className="input-field" value={form.total_experience} onChange={(e) => setForm({ ...form, total_experience: e.target.value })} />
            </div>
            <div>
              <label className="block text-xs text-slate-400 mb-1">Work Authorization</label>
              <input className="input-field" value={form.work_authorization} onChange={(e) => setForm({ ...form, work_authorization: e.target.value })} />
            </div>
            <div>
              <label className="block text-xs text-slate-400 mb-1">Availability</label>
              <input className="input-field" value={form.availability} onChange={(e) => setForm({ ...form, availability: e.target.value })} />
            </div>
            <div>
              <label className="block text-xs text-slate-400 mb-1">Relocation Preference</label>
              <input className="input-field" value={form.relocation_preference} onChange={(e) => setForm({ ...form, relocation_preference: e.target.value })} />
            </div>
            <div>
              <label className="block text-xs text-slate-400 mb-1">LinkedIn Profile URL</label>
              <input className="input-field" value={form.linkedin_profile || ''} onChange={(e) => setForm({ ...form, linkedin_profile: e.target.value })} />
            </div>
          </div>
          <div>
            <label className="block text-xs text-slate-400 mb-1">Technical Skills (comma separated)</label>
            <input className="input-field" placeholder="Java, Spring Boot, Microservices, AWS, PostgreSQL" value={form.technical_skills} onChange={(e) => setForm({ ...form, technical_skills: e.target.value })} />
          </div>
          <div>
            <label className="block text-xs text-slate-400 mb-1">Professional Summary Bio</label>
            <textarea rows={3} className="input-field" value={form.summary_bio || ''} onChange={(e) => setForm({ ...form, summary_bio: e.target.value })} />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={() => setModalOpen(false)} className="btn-secondary">Cancel</button>
            <button type="submit" className="btn-primary">{editingId ? 'Save Changes' : 'Create Candidate'}</button>
          </div>
        </form>
      </Modal>

      {/* Profile Detail Modal */}
      <Modal open={!!profileCandidate} onClose={() => setProfileCandidate(null)} title={profileCandidate?.full_name || 'Candidate Profile'}>
        {profileCandidate && (
          <div className="space-y-4 text-sm">
            <div className="grid grid-cols-2 gap-3 bg-[#131922] p-4 rounded-lg border border-slate-800">
              <div><span className="text-slate-400 text-xs">Email:</span> <div className="text-white">{profileCandidate.email}</div></div>
              <div><span className="text-slate-400 text-xs">Target Role:</span> <div className="text-white">{profileCandidate.target_role}</div></div>
              <div><span className="text-slate-400 text-xs">Experience:</span> <div className="text-white">{profileCandidate.total_experience} years</div></div>
              <div><span className="text-slate-400 text-xs">Authorization:</span> <div className="text-white">{profileCandidate.work_authorization}</div></div>
              <div><span className="text-slate-400 text-xs">Availability:</span> <div className="text-white">{profileCandidate.availability}</div></div>
              <div><span className="text-slate-400 text-xs">Relocation:</span> <div className="text-white">{profileCandidate.relocation_preference}</div></div>
            </div>
            {profileCandidate.summary_bio && (
              <div>
                <h4 className="text-xs uppercase text-slate-400 mb-1">Summary</h4>
                <p className="text-slate-200">{profileCandidate.summary_bio}</p>
              </div>
            )}
            <div>
              <h4 className="text-xs uppercase text-slate-400 mb-2">Resume History</h4>
              {candidateResumes.length === 0 ? (
                <p className="text-xs text-slate-500">No resumes uploaded or customized yet.</p>
              ) : (
                <div className="space-y-2">
                  {candidateResumes.map((r) => (
                    <div key={r.id} className="flex items-center justify-between p-2.5 rounded-lg bg-[#131922] border border-slate-800">
                      <div>
                        <div className="font-medium text-slate-200">{r.title}</div>
                        <div className="text-xs text-slate-400">Type: {r.version_type} · Match: {r.match_score}%</div>
                      </div>
                      <StatusBadge value={r.approval_status} />
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        )}
      </Modal>
    </div>
  )
}
