import React, { useEffect, useState } from 'react'
import { Ban, CheckCircle2, Download, Plus, Search, Trash2, Upload } from 'lucide-react'
import { candidatesApi, recruitersApi } from '../services/api'
import { AlertBanner, Modal, PageHeader, StatusBadge } from '../components/UI'

export default function RecruitersPage() {
  const [recruiters, setRecruiters] = useState([])
  const [candidates, setCandidates] = useState([])
  const [search, setSearch] = useState('')
  const [addOpen, setAddOpen] = useState(false)
  const [csvPreview, setCsvPreview] = useState(null)
  const [assignCandidateId, setAssignCandidateId] = useState('')
  const [msg, setMsg] = useState(null)
  const [form, setForm] = useState({
    recruiter_name: '',
    recruiter_email: '',
    company: '',
    linkedin_url: '',
    location: 'Dallas, TX',
    source: 'manual',
    consent_status: 'consented',
    job_role: '',
    job_description: '',
    job_post_url: '',
    candidate_id: '',
  })

  const load = async () => {
    try {
      const [recs, cands] = await Promise.all([
        recruitersApi.list(search ? { search } : {}),
        candidatesApi.list(),
      ])
      setRecruiters(recs)
      setCandidates(cands)
    } catch {
      setMsg({ type: 'error', text: 'Failed to load recruiters' })
    }
  }

  useEffect(() => {
    load()
  }, [])

  const handleAdd = async (e) => {
    e.preventDefault()
    try {
      const payload = {
        ...form,
        candidate_id: form.candidate_id ? Number(form.candidate_id) : null,
      }
      await recruitersApi.create(payload)
      setAddOpen(false)
      setMsg({ type: 'success', text: 'Recruiter lead saved.' })
      await load()
    } catch (err) {
      setMsg({ type: 'error', text: err.response?.data?.detail || 'Failed to add recruiter' })
    }
  }

  const handleCsvSelect = async (file) => {
    if (!file) return
    try {
      const preview = await recruitersApi.previewCsv(file)
      setCsvPreview(preview)
    } catch (err) {
      setMsg({ type: 'error', text: err.response?.data?.detail || 'CSV preview failed' })
    }
  }

  const toggleRowAccept = (idx) => {
    setCsvPreview((prev) => ({
      ...prev,
      rows: prev.rows.map((r) => (r.row_index === idx ? { ...r, accept: !r.accept } : r)),
    }))
  }

  const handleCommitCsv = async () => {
    try {
      const res = await recruitersApi.commitCsv({
        candidate_id: assignCandidateId ? Number(assignCandidateId) : null,
        rows: csvPreview.rows,
      })
      setCsvPreview(null)
      setMsg({
        type: 'success',
        text: `Imported ${res.imported_recruiters} recruiters and ${res.imported_jobs} jobs (skipped ${res.skipped_duplicates} duplicates).`,
      })
      await load()
    } catch (err) {
      setMsg({ type: 'error', text: err.response?.data?.detail || 'Import failed' })
    }
  }

  const toggleConsent = async (r) => {
    const next = r.consent_status === 'opted_out' ? 'consented' : 'opted_out'
    try {
      await recruitersApi.update(r.id, {
        consent_status: next,
        suppression_reason: next === 'opted_out' ? 'Manually opted out via dashboard' : '',
      })
      await load()
    } catch {
      setMsg({ type: 'error', text: 'Failed to update consent status' })
    }
  }

  const handleDelete = async (id) => {
    if (!window.confirm('Delete this recruiter and their jobs/outreach?')) return
    await recruitersApi.remove(id)
    await load()
  }

  return (
    <div>
      <PageHeader
        title="Recruiters & Lead Discovery"
        subtitle="Import CSV leads with compliance review, validate emails, detect duplicates, and manage opt-outs."
        actions={
          <>
            <a href={recruitersApi.exportCsvUrl} className="btn-secondary">
              <Download className="w-4 h-4" /> Export CSV
            </a>
            <label className="btn-secondary cursor-pointer">
              <Upload className="w-4 h-4" /> Import CSV
              <input type="file" accept=".csv" className="hidden" onChange={(e) => handleCsvSelect(e.target.files?.[0])} />
            </label>
            <button onClick={() => setAddOpen(true)} className="btn-primary">
              <Plus className="w-4 h-4" /> Add Recruiter
            </button>
          </>
        }
      />

      {msg && <AlertBanner type={msg.type} message={msg.text} onClose={() => setMsg(null)} />}

      <div className="mb-4 flex gap-2">
        <div className="relative flex-1 max-w-md">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
          <input
            className="input-field pl-9"
            placeholder="Search by recruiter name, email, or company..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && load()}
          />
        </div>
        <button onClick={load} className="btn-secondary">Search</button>
      </div>

      <div className="glass-card overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="bg-[#131922] text-xs uppercase text-slate-400 border-b border-slate-800">
              <tr>
                <th className="px-4 py-3">Recruiter</th>
                <th className="px-4 py-3">Company</th>
                <th className="px-4 py-3">Location</th>
                <th className="px-4 py-3">Source</th>
                <th className="px-4 py-3">Consent</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {recruiters.length === 0 && (
                <tr>
                  <td colSpan={6} className="px-4 py-8 text-center text-slate-500">
                    No recruiters imported yet. Add manually or import an authorized CSV file.
                  </td>
                </tr>
              )}
              {recruiters.map((r) => (
                <tr key={r.id} className="hover:bg-slate-800/30">
                  <td className="px-4 py-3">
                    <div className="font-medium text-white">{r.recruiter_name}</div>
                    <div className="text-xs text-slate-400">{r.recruiter_email}</div>
                  </td>
                  <td className="px-4 py-3 text-slate-300">{r.company || '—'}</td>
                  <td className="px-4 py-3 text-slate-300">{r.location || '—'}</td>
                  <td className="px-4 py-3 text-xs text-slate-400">{r.source}</td>
                  <td className="px-4 py-3"><StatusBadge value={r.consent_status} /></td>
                  <td className="px-4 py-3 text-right">
                    <div className="inline-flex items-center gap-1.5">
                      <button
                        onClick={() => toggleConsent(r)}
                        title={r.consent_status === 'opted_out' ? 'Restore consent' : 'Mark Opted Out'}
                        className="btn-secondary px-2.5 py-1 text-xs"
                      >
                        {r.consent_status === 'opted_out' ? <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" /> : <Ban className="w-3.5 h-3.5 text-amber-400" />}
                      </button>
                      <button onClick={() => handleDelete(r.id)} className="btn-danger px-2.5 py-1">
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

      {/* Add Recruiter Modal */}
      <Modal open={addOpen} onClose={() => setAddOpen(false)} title="Add Recruiter & Optional Job Opportunity">
        <form onSubmit={handleAdd} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs text-slate-400 mb-1">Recruiter Name *</label>
              <input className="input-field" required value={form.recruiter_name} onChange={(e) => setForm({ ...form, recruiter_name: e.target.value })} />
            </div>
            <div>
              <label className="block text-xs text-slate-400 mb-1">Recruiter Email *</label>
              <input type="email" className="input-field" required value={form.recruiter_email} onChange={(e) => setForm({ ...form, recruiter_email: e.target.value })} />
            </div>
            <div>
              <label className="block text-xs text-slate-400 mb-1">Company</label>
              <input className="input-field" value={form.company} onChange={(e) => setForm({ ...form, company: e.target.value })} />
            </div>
            <div>
              <label className="block text-xs text-slate-400 mb-1">Location</label>
              <input className="input-field" value={form.location} onChange={(e) => setForm({ ...form, location: e.target.value })} />
            </div>
            <div>
              <label className="block text-xs text-slate-400 mb-1">LinkedIn Profile URL</label>
              <input className="input-field" value={form.linkedin_url} onChange={(e) => setForm({ ...form, linkedin_url: e.target.value })} />
            </div>
            <div>
              <label className="block text-xs text-slate-400 mb-1">Associate Candidate</label>
              <select className="input-field" value={form.candidate_id} onChange={(e) => setForm({ ...form, candidate_id: e.target.value })}>
                <option value="">None</option>
                {candidates.map((c) => <option key={c.id} value={c.id}>{c.full_name}</option>)}
              </select>
            </div>
          </div>
          <div className="border-t border-slate-800 pt-3 space-y-3">
            <div className="text-xs font-semibold text-slate-300 uppercase">Optional Job Requirement</div>
            <input className="input-field" placeholder="Job Role (e.g. Senior Java Developer)" value={form.job_role} onChange={(e) => setForm({ ...form, job_role: e.target.value })} />
            <textarea rows={3} className="input-field" placeholder="Paste Job Description..." value={form.job_description} onChange={(e) => setForm({ ...form, job_description: e.target.value })} />
          </div>
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setAddOpen(false)} className="btn-secondary">Cancel</button>
            <button type="submit" className="btn-primary">Save Lead</button>
          </div>
        </form>
      </Modal>

      {/* CSV Import Review Modal */}
      <Modal open={!!csvPreview} onClose={() => setCsvPreview(null)} title="Review CSV Lead Import" maxWidth="max-w-5xl">
        {csvPreview && (
          <div className="space-y-4">
            <div className="grid grid-cols-2 sm:grid-cols-5 gap-2 text-xs">
              <div className="bg-[#131922] p-2.5 rounded border border-slate-800">Total: <b>{csvPreview.total_rows}</b></div>
              <div className="bg-[#131922] p-2.5 rounded border border-slate-800">Valid Emails: <b>{csvPreview.valid_rows}</b></div>
              <div className="bg-[#131922] p-2.5 rounded border border-slate-800">Qualified: <b className="text-emerald-400">{csvPreview.qualified_rows}</b></div>
              <div className="bg-[#131922] p-2.5 rounded border border-slate-800">Duplicates: <b className="text-amber-400">{csvPreview.duplicate_rows}</b></div>
              <div className="bg-[#131922] p-2.5 rounded border border-slate-800">Excluded: <b className="text-rose-400">{csvPreview.excluded_rows}</b></div>
            </div>

            <div className="flex items-center gap-3">
              <label className="text-xs text-slate-400">Assign imported jobs to candidate:</label>
              <select className="input-field max-w-xs" value={assignCandidateId} onChange={(e) => setAssignCandidateId(e.target.value)}>
                <option value="">Unassigned</option>
                {candidates.map((c) => <option key={c.id} value={c.id}>{c.full_name}</option>)}
              </select>
            </div>

            <div className="max-h-80 overflow-y-auto border border-slate-800 rounded-lg">
              <table className="w-full text-left text-xs">
                <thead className="bg-[#131922] text-slate-400 sticky top-0">
                  <tr>
                    <th className="p-2.5">Accept</th>
                    <th className="p-2.5">Recruiter</th>
                    <th className="p-2.5">Job Role & Location</th>
                    <th className="p-2.5">Qualification</th>
                    <th className="p-2.5">Notes</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800">
                  {csvPreview.rows.map((r) => (
                    <tr key={r.row_index}>
                      <td className="p-2.5">
                        <input
                          type="checkbox"
                          checked={r.accept}
                          disabled={!r.email_valid}
                          onChange={() => toggleRowAccept(r.row_index)}
                        />
                      </td>
                      <td className="p-2.5">
                        <div className="text-white font-medium">{r.recruiter_name}</div>
                        <div className="text-slate-400">{r.recruiter_email}</div>
                      </td>
                      <td className="p-2.5">
                        <div className="text-slate-200">{r.job_role}</div>
                        <div className="text-slate-400">{r.location}</div>
                      </td>
                      <td className="p-2.5"><StatusBadge value={r.qualification_status} /></td>
                      <td className="p-2.5 text-slate-400">
                        {r.exclusion_reasons?.length ? r.exclusion_reasons.join('; ') : 'Ready to import'}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="flex justify-end gap-2">
              <button onClick={() => setCsvPreview(null)} className="btn-secondary">Cancel</button>
              <button onClick={handleCommitCsv} className="btn-primary">Accept & Import Selected</button>
            </div>
          </div>
        )}
      </Modal>
    </div>
  )
}
