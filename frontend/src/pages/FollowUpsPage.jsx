import React, { useEffect, useState } from 'react'
import { Check, Clock3, Send, Sparkles, X } from 'lucide-react'
import { followupsApi } from '../services/api'
import { AlertBanner, PageHeader, StatusBadge } from '../components/UI'

export default function FollowUpsPage() {
  const [followups, setFollowups] = useState([])
  const [eligible, setEligible] = useState([])
  const [msg, setMsg] = useState(null)

  const load = async () => {
    try {
      const [f, e] = await Promise.all([followupsApi.list(), followupsApi.eligible()])
      setFollowups(f)
      setEligible(e)
    } catch {
      setMsg({ type: 'error', text: 'Failed to load follow-up data' })
    }
  }

  useEffect(() => {
    load()
  }, [])

  const handleGenerate = async (outreachId) => {
    try {
      await followupsApi.generate({ outreach_id: outreachId })
      setMsg({ type: 'success', text: 'Contextual threaded follow-up drafted.' })
      await load()
    } catch (err) {
      setMsg({ type: 'error', text: err.response?.data?.detail || 'Failed to generate follow-up' })
    }
  }

  const handleAction = async (id, action) => {
    try {
      if (action === 'approve') await followupsApi.approve(id)
      if (action === 'cancel') await followupsApi.cancel(id)
      if (action === 'send') await followupsApi.send(id)
      setMsg({ type: 'success', text: `Follow-up ${action} completed.` })
      await load()
    } catch (err) {
      setMsg({ type: 'error', text: err.response?.data?.detail || `Follow-up ${action} failed` })
    }
  }

  return (
    <div>
      <PageHeader
        title="Follow-up Automation"
        subtitle="Thread-aware follow-ups respecting reply detection, opt-outs, and maximum follow-up limits."
      />

      {msg && <AlertBanner type={msg.type} message={msg.text} onClose={() => setMsg(null)} />}

      {/* Eligible Outreaches */}
      <div className="glass-card p-5 mb-6">
        <h2 className="text-sm font-semibold text-white mb-3 flex items-center gap-2">
          <Clock3 className="w-4 h-4 text-amber-400" /> Outreaches Due for Follow-up ({eligible.length})
        </h2>
        {eligible.length === 0 ? (
          <p className="text-xs text-slate-500">No sent outreaches have reached their follow-up interval yet.</p>
        ) : (
          <div className="space-y-2">
            {eligible.map((o) => (
              <div key={o.id} className="flex flex-wrap items-center justify-between gap-3 p-3 rounded-lg bg-[#131922] border border-slate-800">
                <div>
                  <div className="text-sm font-medium text-white">{o.candidate_name} → {o.recruiter_name} ({o.recruiter_email})</div>
                  <div className="text-xs text-slate-400">Subject: {o.subject} · Follow-ups sent: {o.follow_up_count}</div>
                </div>
                <button onClick={() => handleGenerate(o.id)} className="btn-primary text-xs">
                  <Sparkles className="w-3.5 h-3.5" /> Generate Threaded Follow-up
                </button>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Follow-up Queue & History */}
      <div className="glass-card overflow-hidden">
        <div className="px-5 py-3 border-b border-slate-800 text-sm font-semibold text-white">
          Follow-up Queue & History
        </div>
        <div className="divide-y divide-slate-800/70">
          {followups.length === 0 && (
            <div className="p-6 text-center text-xs text-slate-500">No follow-ups scheduled or sent yet.</div>
          )}
          {followups.map((f) => (
            <div key={f.id} className="p-5 flex flex-col lg:flex-row lg:items-start justify-between gap-4">
              <div className="space-y-1.5 flex-1">
                <div className="flex items-center gap-2">
                  <span className="text-sm font-semibold text-white">Follow-up #{f.sequence_number} — {f.recruiter_name}</span>
                  <StatusBadge value={f.status} />
                </div>
                <div className="text-xs text-slate-400">
                  To: {f.recruiter_email} · Candidate: {f.candidate_name} · In-Reply-To: <span className="font-mono text-[11px]">{f.in_reply_to || '—'}</span>
                </div>
                <div className="text-xs font-medium text-slate-200">{f.subject}</div>
                <p className="text-xs text-slate-400 whitespace-pre-wrap bg-[#131922] p-3 rounded border border-slate-800/80">{f.body_text}</p>
              </div>
              {['pending', 'approved'].includes(f.status) && (
                <div className="flex flex-wrap gap-2 shrink-0">
                  {f.status === 'pending' && (
                    <button onClick={() => handleAction(f.id, 'approve')} className="btn-secondary text-xs">
                      <Check className="w-3.5 h-3.5 text-emerald-400" /> Approve
                    </button>
                  )}
                  <button
                    onClick={() => handleAction(f.id, 'send')}
                    disabled={f.status !== 'approved'}
                    className="btn-primary text-xs"
                  >
                    <Send className="w-3.5 h-3.5" /> Send
                  </button>
                  <button onClick={() => handleAction(f.id, 'cancel')} className="btn-danger text-xs">
                    <X className="w-3.5 h-3.5" /> Cancel
                  </button>
                </div>
              )}
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}
