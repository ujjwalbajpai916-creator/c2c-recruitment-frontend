import React, { useEffect, useState } from 'react'
import { Check, RefreshCw, Save, Send, Sparkles, Trash2, X } from 'lucide-react'
import { candidatesApi, jobsApi, outreachApi, recruitersApi, resumesApi } from '../services/api'
import { AlertBanner, PageHeader, StatusBadge } from '../components/UI'

export default function EmailCampaignsPage() {
  const [campaigns, setCampaigns] = useState([])
  const [candidates, setCandidates] = useState([])
  const [recruiters, setRecruiters] = useState([])
  const [jobs, setJobs] = useState([])
  const [resumes, setResumes] = useState([])
  const [selected, setSelected] = useState(null)
  const [editSubject, setEditSubject] = useState('')
  const [editBody, setEditBody] = useState('')
  const [genForm, setGenForm] = useState({ candidate_id: '', recruiter_id: '', job_post_id: '', resume_id: '', ai_provider: '' })
  const [busy, setBusy] = useState(false)
  const [msg, setMsg] = useState(null)

  const load = async () => {
    try {
      const [o, c, r, j, res] = await Promise.all([
        outreachApi.list(),
        candidatesApi.list(),
        recruitersApi.list(),
        jobsApi.list(),
        resumesApi.list(),
      ])
      setCampaigns(o)
      setCandidates(c)
      setRecruiters(r)
      setJobs(j)
      setResumes(res)
      if (selected) {
        const refreshed = o.find((item) => item.id === selected.id)
        if (refreshed) {
          setSelected(refreshed)
          setEditSubject(refreshed.subject)
          setEditBody(refreshed.body_text)
        }
      }
    } catch {
      setMsg({ type: 'error', text: 'Failed to load email campaigns' })
    }
  }

  useEffect(() => {
    load()
  }, [])

  const selectCampaign = (o) => {
    setSelected(o)
    setEditSubject(o.subject)
    setEditBody(o.body_text)
  }

  const handleGenerate = async (e) => {
    e.preventDefault()
    setBusy(true)
    try {
      const created = await outreachApi.generate({
        candidate_id: Number(genForm.candidate_id),
        recruiter_id: Number(genForm.recruiter_id),
        job_post_id: genForm.job_post_id ? Number(genForm.job_post_id) : null,
        resume_id: genForm.resume_id ? Number(genForm.resume_id) : null,
        ai_provider: genForm.ai_provider || null,
      })
      setMsg({ type: 'success', text: 'Outreach draft generated. Review, edit if needed, and approve before sending.' })
      await load()
      selectCampaign(created)
    } catch (err) {
      setMsg({ type: 'error', text: err.response?.data?.detail || 'Draft generation failed' })
    } finally {
      setBusy(false)
    }
  }

  const handleSaveDraft = async () => {
    if (!selected) return
    try {
      const updated = await outreachApi.update(selected.id, { subject: editSubject, body_text: editBody })
      setMsg({ type: 'info', text: 'Draft saved (requires human approval before send).' })
      await load()
      selectCampaign(updated)
    } catch (err) {
      setMsg({ type: 'error', text: err.response?.data?.detail || 'Save failed' })
    }
  }

  const handleApprove = async (approved) => {
    if (!selected) return
    try {
      const updated = await outreachApi.approve(selected.id, approved)
      setMsg({ type: approved ? 'success' : 'warning', text: approved ? 'Email approved for dispatch.' : 'Email draft rejected.' })
      await load()
      selectCampaign(updated)
    } catch (err) {
      setMsg({ type: 'error', text: err.response?.data?.detail || 'Approval failed' })
    }
  }

  const handleSend = async () => {
    if (!selected) return
    setBusy(true)
    try {
      const sent = await outreachApi.send(selected.id)
      setMsg({ type: 'success', text: `Email sent successfully! Message-ID: ${sent.message_id}` })
      await load()
      selectCampaign(sent)
    } catch (err) {
      setMsg({ type: 'error', text: err.response?.data?.detail || 'Send failed' })
      await load()
    } finally {
      setBusy(false)
    }
  }

  return (
    <div>
      <PageHeader
        title="Email Campaigns"
        subtitle="Generate personalized recruiter emails with human-in-the-loop approval before any dispatch."
      />

      {msg && <AlertBanner type={msg.type} message={msg.text} onClose={() => setMsg(null)} />}

      {/* Generator Bar */}
      <form onSubmit={handleGenerate} className="glass-card p-4 mb-6 grid grid-cols-1 md:grid-cols-6 gap-3 items-end">
        <div>
          <label className="block text-xs text-slate-400 mb-1">Candidate *</label>
          <select className="input-field" required value={genForm.candidate_id} onChange={(e) => setGenForm({ ...genForm, candidate_id: e.target.value })}>
            <option value="">Select...</option>
            {candidates.map((c) => <option key={c.id} value={c.id}>{c.full_name}</option>)}
          </select>
        </div>
        <div>
          <label className="block text-xs text-slate-400 mb-1">Recruiter *</label>
          <select className="input-field" required value={genForm.recruiter_id} onChange={(e) => setGenForm({ ...genForm, recruiter_id: e.target.value })}>
            <option value="">Select...</option>
            {recruiters.map((r) => <option key={r.id} value={r.id}>{r.recruiter_name} ({r.consent_status})</option>)}
          </select>
        </div>
        <div>
          <label className="block text-xs text-slate-400 mb-1">Job Post</label>
          <select className="input-field" value={genForm.job_post_id} onChange={(e) => setGenForm({ ...genForm, job_post_id: e.target.value })}>
            <option value="">Optional...</option>
            {jobs.map((j) => <option key={j.id} value={j.id}>{j.job_role}</option>)}
          </select>
        </div>
        <div>
          <label className="block text-xs text-slate-400 mb-1">Attach Resume</label>
          <select className="input-field" value={genForm.resume_id} onChange={(e) => setGenForm({ ...genForm, resume_id: e.target.value })}>
            <option value="">Optional...</option>
            {resumes.map((r) => <option key={r.id} value={r.id}>{r.title} ({r.approval_status})</option>)}
          </select>
        </div>
        <div>
          <label className="block text-xs text-slate-400 mb-1">AI Provider</label>
          <select className="input-field" value={genForm.ai_provider} onChange={(e) => setGenForm({ ...genForm, ai_provider: e.target.value })}>
            <option value="">Default</option>
            <option value="gemini">Gemini</option>
            <option value="groq">Groq</option>
            <option value="openrouter">OpenRouter</option>
            <option value="mock">Mock</option>
          </select>
        </div>
        <button type="submit" disabled={busy} className="btn-primary">
          <Sparkles className="w-4 h-4" /> Draft Email
        </button>
      </form>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Campaign List */}
        <div className="lg:col-span-5 glass-card p-4 space-y-2 max-h-[650px] overflow-y-auto">
          <h2 className="text-sm font-semibold text-white mb-2">Outreach Queue ({campaigns.length})</h2>
          {campaigns.length === 0 && <p className="text-xs text-slate-500">No outreach drafts yet.</p>}
          {campaigns.map((o) => (
            <button
              key={o.id}
              onClick={() => selectCampaign(o)}
              className={`w-full text-left p-3 rounded-lg border transition ${
                selected?.id === o.id
                  ? 'bg-indigo-500/15 border-indigo-500/40'
                  : 'bg-[#131922] border-slate-800 hover:border-slate-700'
              }`}
            >
              <div className="flex items-center justify-between gap-2">
                <span className="text-sm font-medium text-white truncate">{o.candidate_name} → {o.recruiter_name}</span>
                <StatusBadge value={o.status} />
              </div>
              <div className="text-xs text-slate-400 truncate mt-1">{o.subject}</div>
              <div className="text-[11px] text-slate-500 mt-1 flex justify-between">
                <span>Approval: {o.approval_status}</span>
                <span>{o.sent_at ? `Sent ${new Date(o.sent_at).toLocaleDateString()}` : 'Not sent'}</span>
              </div>
            </button>
          ))}
        </div>

        {/* Editor & Approval Pane */}
        <div className="lg:col-span-7">
          {!selected ? (
            <div className="glass-card p-10 text-center text-sm text-slate-500">
              Select an outreach campaign to preview, edit, approve, or send.
            </div>
          ) : (
            <div className="glass-card p-5 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800 pb-3">
                <div>
                  <div className="text-sm font-semibold text-white">To: {selected.recruiter_name} &lt;{selected.recruiter_email}&gt;</div>
                  <div className="text-xs text-slate-400">Candidate: {selected.candidate_name} · Approval: <StatusBadge value={selected.approval_status} /></div>
                </div>
                <button
                  onClick={async () => { await outreachApi.remove(selected.id); setSelected(null); load() }}
                  className="btn-danger"
                >
                  <Trash2 className="w-3.5 h-3.5" /> Delete
                </button>
              </div>

              <div>
                <label className="block text-xs text-slate-400 mb-1">Subject</label>
                <input
                  className="input-field"
                  disabled={!!selected.sent_at}
                  value={editSubject}
                  onChange={(e) => setEditSubject(e.target.value)}
                />
              </div>
              <div>
                <label className="block text-xs text-slate-400 mb-1">Email Body</label>
                <textarea
                  rows={11}
                  className="input-field font-sans leading-relaxed"
                  disabled={!!selected.sent_at}
                  value={editBody}
                  onChange={(e) => setEditBody(e.target.value)}
                />
              </div>

              {selected.failure_reason && (
                <div className="text-xs text-rose-300 bg-rose-500/10 border border-rose-500/30 rounded p-2.5">
                  Error: {selected.failure_reason}
                </div>
              )}

              {!selected.sent_at && (
                <div className="flex flex-wrap items-center justify-between gap-2 pt-2">
                  <div className="flex gap-2">
                    <button onClick={handleSaveDraft} className="btn-secondary text-xs">
                      <Save className="w-3.5 h-3.5" /> Save Draft
                    </button>
                    <button
                      onClick={() =>
                        outreachApi.generate({
                          candidate_id: selected.candidate_id,
                          recruiter_id: selected.recruiter_id,
                          job_post_id: selected.job_post_id,
                          resume_id: selected.resume_id,
                        }).then((u) => { load(); selectCampaign(u) })
                      }
                      className="btn-secondary text-xs"
                    >
                      <RefreshCw className="w-3.5 h-3.5" /> Regenerate
                    </button>
                  </div>
                  <div className="flex gap-2">
                    <button onClick={() => handleApprove(false)} className="btn-danger text-xs">
                      <X className="w-3.5 h-3.5" /> Reject
                    </button>
                    <button onClick={() => handleApprove(true)} className="btn-secondary text-xs border-emerald-500/40 text-emerald-300">
                      <Check className="w-3.5 h-3.5" /> Approve
                    </button>
                    <button
                      onClick={handleSend}
                      disabled={busy || selected.approval_status !== 'approved'}
                      className="btn-primary text-xs"
                      title={selected.approval_status !== 'approved' ? 'Approve draft first' : 'Send email now'}
                    >
                      <Send className="w-3.5 h-3.5" /> Send Approved Email
                    </button>
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
