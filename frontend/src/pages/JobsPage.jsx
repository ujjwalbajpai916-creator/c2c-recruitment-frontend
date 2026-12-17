import React, { useEffect, useState } from 'react'
import { Globe, Plus, RefreshCw, Sparkles, Trash2 } from 'lucide-react'
import { useNavigate } from 'react-router-dom'
import { candidatesApi, jobsApi, recruitersApi } from '../services/api'
import { AlertBanner, Modal, PageHeader, StatusBadge } from '../components/UI'

export default function JobsPage() {
  const [jobs, setJobs] = useState([])
  const [candidates, setCandidates] = useState([])
  const [recruiters, setRecruiters] = useState([])
  const [statusFilter, setStatusFilter] = useState('')
  const [roleFilter, setRoleFilter] = useState('')
  const [locationFilter, setLocationFilter] = useState('')
  const [addOpen, setAddOpen] = useState(false)
  const [extractUrlInput, setExtractUrlInput] = useState('')
  const [msg, setMsg] = useState(null)
  const navigate = useNavigate()

  const [form, setForm] = useState({
    recruiter_id: '',
    candidate_id: '',
    job_role: '',
    location: 'USA / Remote',
    job_post_url: '',
    job_description: '',
  })

  const load = async () => {
    try {
      const params = {}
      if (statusFilter) params.qualification_status = statusFilter
      if (roleFilter) params.role = roleFilter
      if (locationFilter) params.location = locationFilter
      const [j, c, r] = await Promise.all([
        jobsApi.list(params),
        candidatesApi.list(),
        recruitersApi.list(),
      ])
      setJobs(j)
      setCandidates(c)
      setRecruiters(r)
    } catch {
      setMsg({ type: 'error', text: 'Failed to load job opportunities' })
    }
  }

  useEffect(() => {
    load()
  }, [statusFilter])

  const handleCreate = async (e) => {
    e.preventDefault()
    try {
      await jobsApi.create({
        ...form,
        recruiter_id: Number(form.recruiter_id),
        candidate_id: form.candidate_id ? Number(form.candidate_id) : null,
      })
      setAddOpen(false)
      setMsg({ type: 'success', text: 'Job opportunity created and evaluated against filter rules.' })
      await load()
    } catch (err) {
      setMsg({ type: 'error', text: err.response?.data?.detail || 'Failed to create job' })
    }
  }

  const handleExtractUrl = async () => {
    if (!extractUrlInput.trim()) return
    try {
      const res = await jobsApi.extractUrl(extractUrlInput.trim())
      setForm((f) => ({
        ...f,
        job_post_url: res.url,
        job_role: f.job_role || res.title,
        job_description: res.text,
      }))
      setMsg({ type: 'success', text: 'Extracted text from authorized URL.' })
    } catch (err) {
      setMsg({ type: 'error', text: err.response?.data?.detail || 'URL extraction blocked or failed' })
    }
  }

  const handleAssignCandidate = async (jobId, candidateId) => {
    await jobsApi.update(jobId, { candidate_id: candidateId ? Number(candidateId) : null })
    await load()
  }

  const handleReevaluate = async (jobId) => {
    await jobsApi.reevaluate(jobId)
    await load()
  }

  return (
    <div>
      <PageHeader
        title="Job Opportunities"
        subtitle="Filter C2C roles by skills, target locations, and exclusion rules before customizing resumes."
        actions={
          <button onClick={() => setAddOpen(true)} className="btn-primary">
            <Plus className="w-4 h-4" /> Add Job Opportunity
          </button>
        }
      />

      {msg && <AlertBanner type={msg.type} message={msg.text} onClose={() => setMsg(null)} />}

      <div className="glass-card p-4 mb-6 flex flex-wrap gap-3 items-center">
        <select className="input-field w-44" value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
          <option value="">All Statuses</option>
          <option value="qualified">Qualified</option>
          <option value="accepted">Accepted</option>
          <option value="excluded">Excluded</option>
        </select>
        <input className="input-field w-48" placeholder="Filter by role..." value={roleFilter} onChange={(e) => setRoleFilter(e.target.value)} />
        <input className="input-field w-48" placeholder="Filter by location..." value={locationFilter} onChange={(e) => setLocationFilter(e.target.value)} />
        <button onClick={load} className="btn-secondary">Apply Filters</button>
      </div>

      <div className="space-y-4">
        {jobs.length === 0 && (
          <div className="glass-card p-8 text-center text-sm text-slate-500">
            No job opportunities match the current filters.
          </div>
        )}
        {jobs.map((j) => (
          <div key={j.id} className="glass-card p-5">
            <div className="flex flex-col lg:flex-row lg:items-start lg:justify-between gap-4">
              <div className="space-y-2 flex-1">
                <div className="flex flex-wrap items-center gap-2">
                  <h3 className="text-base font-semibold text-white">{j.job_role}</h3>
                  <StatusBadge value={j.qualification_status} />
                  {j.skill_match_score !== null && (
                    <span className="px-2 py-0.5 rounded bg-indigo-500/15 text-indigo-300 text-xs font-medium">
                      Skill Match: {j.skill_match_score}%
                    </span>
                  )}
                </div>
                <div className="text-xs text-slate-400">
                  Recruiter: <span className="text-slate-200">{j.recruiter_name}</span> ({j.recruiter_company || j.recruiter_email}) · Location: {j.location || 'Remote'}
                </div>
                <p className="text-sm text-slate-300 line-clamp-3">{j.job_description}</p>
                {j.extracted_keywords?.length > 0 && (
                  <div className="flex flex-wrap gap-1 pt-1">
                    {j.extracted_keywords.map((kw) => (
                      <span key={kw} className="px-2 py-0.5 rounded bg-[#18202c] text-slate-300 text-xs border border-slate-700/60">
                        {kw}
                      </span>
                    ))}
                  </div>
                )}
                {j.exclusion_reasons?.length > 0 && (
                  <div className="text-xs text-rose-300">
                    Filter notes: {j.exclusion_reasons.join(' | ')}
                  </div>
                )}
              </div>

              <div className="flex flex-col gap-2 min-w-[220px]">
                <select
                  className="input-field text-xs"
                  value={j.candidate_id || ''}
                  onChange={(e) => handleAssignCandidate(j.id, e.target.value)}
                >
                  <option value="">Assign Candidate...</option>
                  {candidates.map((c) => <option key={c.id} value={c.id}>{c.full_name}</option>)}
                </select>
                <div className="flex gap-2">
                  <button
                    onClick={() => navigate(`/resumes?candidateId=${j.candidate_id || ''}&jobId=${j.id}`)}
                    className="btn-primary flex-1 text-xs py-1.5"
                  >
                    <Sparkles className="w-3.5 h-3.5" /> Tailor Resume
                  </button>
                  <button onClick={() => handleReevaluate(j.id)} className="btn-secondary px-2.5 py-1.5" title="Re-evaluate filter rules">
                    <RefreshCw className="w-3.5 h-3.5" />
                  </button>
                  <button onClick={async () => { await jobsApi.remove(j.id); load() }} className="btn-danger px-2.5 py-1.5">
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>
            </div>
          </div>
        ))}
      </div>

      <Modal open={addOpen} onClose={() => setAddOpen(false)} title="Add Job Opportunity">
        <form onSubmit={handleCreate} className="space-y-4">
          <div className="bg-[#131922] p-3 rounded-lg border border-slate-800 space-y-2">
            <label className="block text-xs text-slate-400">Optional: Extract from Authorized Public Job URL (Playwright)</label>
            <div className="flex gap-2">
              <input
                className="input-field"
                placeholder="https://company.example.com/careers/java-c2c"
                value={extractUrlInput}
                onChange={(e) => setExtractUrlInput(e.target.value)}
              />
              <button type="button" onClick={handleExtractUrl} className="btn-secondary shrink-0">
                <Globe className="w-4 h-4" /> Fetch
              </button>
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs text-slate-400 mb-1">Recruiter *</label>
              <select className="input-field" required value={form.recruiter_id} onChange={(e) => setForm({ ...form, recruiter_id: e.target.value })}>
                <option value="">Select Recruiter...</option>
                {recruiters.map((r) => <option key={r.id} value={r.id}>{r.recruiter_name} ({r.recruiter_email})</option>)}
              </select>
            </div>
            <div>
              <label className="block text-xs text-slate-400 mb-1">Candidate</label>
              <select className="input-field" value={form.candidate_id} onChange={(e) => setForm({ ...form, candidate_id: e.target.value })}>
                <option value="">Unassigned</option>
                {candidates.map((c) => <option key={c.id} value={c.id}>{c.full_name}</option>)}
              </select>
            </div>
            <div>
              <label className="block text-xs text-slate-400 mb-1">Job Role *</label>
              <input className="input-field" required value={form.job_role} onChange={(e) => setForm({ ...form, job_role: e.target.value })} />
            </div>
            <div>
              <label className="block text-xs text-slate-400 mb-1">Location</label>
              <input className="input-field" value={form.location} onChange={(e) => setForm({ ...form, location: e.target.value })} />
            </div>
          </div>
          <div>
            <label className="block text-xs text-slate-400 mb-1">Job Description *</label>
            <textarea rows={5} required className="input-field" value={form.job_description} onChange={(e) => setForm({ ...form, job_description: e.target.value })} />
          </div>
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setAddOpen(false)} className="btn-secondary">Cancel</button>
            <button type="submit" className="btn-primary">Save & Filter Job</button>
          </div>
        </form>
      </Modal>
    </div>
  )
}
