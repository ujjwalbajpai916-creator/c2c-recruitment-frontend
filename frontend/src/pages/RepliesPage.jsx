import React, { useEffect, useState } from 'react'
import { CheckCheck, Inbox, RefreshCw, ShieldAlert } from 'lucide-react'
import { outreachApi, repliesApi } from '../services/api'
import { AlertBanner, Modal, PageHeader, StatusBadge } from '../components/UI'

export default function RepliesPage() {
  const [replies, setReplies] = useState([])
  const [sentOutreaches, setSentOutreaches] = useState([])
  const [simOpen, setSimOpen] = useState(false)
  const [simForm, setSimForm] = useState({ outreach_id: '', body_text: '' })
  const [busy, setBusy] = useState(false)
  const [msg, setMsg] = useState(null)

  const load = async () => {
    try {
      const [reps, outs] = await Promise.all([repliesApi.list(), outreachApi.list()])
      setReplies(reps)
      setSentOutreaches(outs.filter((o) => o.sent_at))
    } catch {
      setMsg({ type: 'error', text: 'Failed to load replies' })
    }
  }

  useEffect(() => {
    load()
  }, [])

  const handleImapSync = async () => {
    setBusy(true)
    try {
      const res = await repliesApi.sync()
      setMsg({
        type: 'success',
        text: `IMAP sync checked ${res.checked_messages} messages: ${res.matched_replies} new replies, ${res.opt_outs_detected} opt-outs.`,
      })
      await load()
    } catch (err) {
      setMsg({ type: 'error', text: err.response?.data?.detail || 'IMAP sync failed' })
    } finally {
      setBusy(false)
    }
  }

  const handleSimulate = async (e) => {
    e.preventDefault()
    try {
      const res = await repliesApi.simulate({
        outreach_id: Number(simForm.outreach_id),
        body_text: simForm.body_text,
      })
      setSimOpen(false)
      setMsg({
        type: 'success',
        text: `Simulated reply matched (${res.opt_outs_detected ? 'Opt-out detected & recruiter suppressed' : 'Marked as Replied'}).`,
      })
      await load()
    } catch (err) {
      setMsg({ type: 'error', text: err.response?.data?.detail || 'Simulation failed' })
    }
  }

  return (
    <div>
      <PageHeader
        title="Reply Inbox"
        subtitle="Synchronize IMAP threads, detect recruiter responses automatically, and honor opt-outs immediately."
        actions={
          <>
            <button onClick={() => setSimOpen(true)} className="btn-secondary">
              Test Reply Matching
            </button>
            <button onClick={handleImapSync} disabled={busy} className="btn-primary">
              <RefreshCw className={`w-4 h-4 ${busy ? 'animate-spin' : ''}`} /> Sync IMAP Replies
            </button>
          </>
        }
      />

      {msg && <AlertBanner type={msg.type} message={msg.text} onClose={() => setMsg(null)} />}

      <div className="glass-card divide-y divide-slate-800/70">
        {replies.length === 0 && (
          <div className="p-10 text-center text-sm text-slate-500 flex flex-col items-center gap-2">
            <Inbox className="w-8 h-8 text-slate-600" />
            No recruiter replies synced yet. Click "Sync IMAP Replies" once IMAP is configured.
          </div>
        )}
        {replies.map((r) => (
          <div key={r.id} className={`p-5 ${r.is_read ? 'opacity-80' : 'bg-indigo-500/[0.03]'}`}>
            <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
              <div className="flex items-center gap-2">
                <span className="font-semibold text-white text-sm">{r.recruiter_name || r.sender_email}</span>
                <span className="text-xs text-slate-400">&lt;{r.sender_email}&gt;</span>
                {r.is_opt_out ? (
                  <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-rose-500/20 text-rose-300 text-xs border border-rose-500/30">
                    <ShieldAlert className="w-3 h-3" /> Opt-Out Requested
                  </span>
                ) : (
                  <StatusBadge value="Replied" />
                )}
              </div>
              <div className="flex items-center gap-3 text-xs text-slate-400">
                <span>{new Date(r.received_at).toLocaleString()}</span>
                {!r.is_read && (
                  <button
                    onClick={async () => { await repliesApi.markRead(r.id); load() }}
                    className="btn-secondary text-xs px-2.5 py-1"
                  >
                    <CheckCheck className="w-3.5 h-3.5" /> Mark Read
                  </button>
                )}
              </div>
            </div>
            <div className="text-xs text-indigo-300 mb-1">
              {r.subject} · Candidate: {r.candidate_name} ({r.job_role || 'C2C'})
            </div>
            <p className="text-sm text-slate-200 whitespace-pre-wrap bg-[#131922] p-3 rounded-lg border border-slate-800 mt-2">
              {r.body_text}
            </p>
          </div>
        ))}
      </div>

      <Modal open={simOpen} onClose={() => setSimOpen(false)} title="Simulate Inbound Reply (Local Verification)">
        <form onSubmit={handleSimulate} className="space-y-4">
          <div>
            <label className="block text-xs text-slate-400 mb-1">Sent Outreach Thread *</label>
            <select className="input-field" required value={simForm.outreach_id} onChange={(e) => setSimForm({ ...simForm, outreach_id: e.target.value })}>
              <option value="">Select sent outreach...</option>
              {sentOutreaches.map((o) => <option key={o.id} value={o.id}>{o.recruiter_email} — {o.subject}</option>)}
            </select>
          </div>
          <div>
            <label className="block text-xs text-slate-400 mb-1">Reply Body (include "unsubscribe" to test opt-out)</label>
            <textarea rows={4} required className="input-field" value={simForm.body_text} onChange={(e) => setSimForm({ ...simForm, body_text: e.target.value })} />
          </div>
          <div className="flex justify-end gap-2">
            <button type="button" onClick={() => setSimOpen(false)} className="btn-secondary">Cancel</button>
            <button type="submit" className="btn-primary">Process Inbound Reply</button>
          </div>
        </form>
      </Modal>
    </div>
  )
}
