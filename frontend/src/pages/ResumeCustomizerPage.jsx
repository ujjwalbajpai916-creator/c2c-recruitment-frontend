import React, { useEffect, useState } from 'react'
import { Check, Download, Eye, FileText, ShieldAlert, Sparkles, X } from 'lucide-react'
import { useSearchParams } from 'react-router-dom'
import { candidatesApi, jobsApi, resumesApi } from '../services/api'
import { AlertBanner, PageHeader, StatusBadge } from '../components/UI'

export default function ResumeCustomizerPage() {
  const [searchParams] = useSearchParams()
  const [candidates, setCandidates] = useState([])
  const [jobs, setJobs] = useState([])
  const [resumes, setResumes] = useState([])
  const [selectedCandidate, setSelectedCandidate] = useState(searchParams.get('candidateId') || '')
  const [selectedJob, setSelectedJob] = useState(searchParams.get('jobId') || '')
  const [aiProvider, setAiProvider] = useState('')
  const [activeResume, setActiveResume] = useState(null)
  const [busy, setBusy] = useState(false)
  const [msg, setMsg] = useState(null)

  const load = async () => {
    try {
      const [c, j, r] = await Promise.all([
        candidatesApi.list(),
        jobsApi.list(),
        resumesApi.list({ version_type: 'customized' }),
      ])
      setCandidates(c)
      setJobs(j)
      setResumes(r)
      if (!activeResume && r.length > 0) setActiveResume(r[0])
    } catch {
      setMsg({ type: 'error', text: 'Failed to load resume customizer data' })
    }
  }

  useEffect(() => {
    load()
  }, [])

  const handleCustomize = async (e) => {
    e.preventDefault()
    if (!selectedCandidate || !selectedJob) {
      setMsg({ type: 'warning', text: 'Select both a candidate and a target job opportunity.' })
      return
    }
    setBusy(true)
    setMsg(null)
    try {
      const res = await resumesApi.customize({
        candidate_id: Number(selectedCandidate),
        job_post_id: Number(selectedJob),
        ai_provider: aiProvider || null,
      })
      setActiveResume(res)
      setMsg({ type: 'success', text: 'Resume customized and PDF generated. Review and approve before outreach.' })
      await load()
    } catch (err) {
      setMsg({ type: 'error', text: err.response?.data?.detail || 'Resume customization failed' })
    } finally {
      setBusy(false)
    }
  }

  const handleApprove = async (approved) => {
    if (!activeResume) return
    try {
      const updated = await resumesApi.approve(activeResume.id, approved)
      setActiveResume(updated)
      setMsg({
        type: approved ? 'success' : 'info',
        text: approved ? 'Customized resume approved for outreach.' : 'Customized resume rejected.',
      })
      await load()
    } catch {
      setMsg({ type: 'error', text: 'Approval update failed' })
    }
  }

  return (
    <div>
      <PageHeader
        title="AI Resume Customizer"
        subtitle="Tailor resumes ethically without fabrication, compare side-by-side, preview PDF, and approve for outreach."
      />

      {msg && <AlertBanner type={msg.type} message={msg.text} onClose={() => setMsg(null)} />}

      <form onSubmit={handleCustomize} className="glass-card p-5 mb-6 grid grid-cols-1 md:grid-cols-4 gap-3 items-end">
        <div>
          <label className="block text-xs text-slate-400 mb-1">Candidate *</label>
          <select className="input-field" value={selectedCandidate} onChange={(e) => setSelectedCandidate(e.target.value)} required>
            <option value="">Select Candidate...</option>
            {candidates.map((c) => <option key={c.id} value={c.id}>{c.full_name} ({c.target_role})</option>)}
          </select>
        </div>
        <div>
          <label className="block text-xs text-slate-400 mb-1">Target Job Opportunity *</label>
          <select className="input-field" value={selectedJob} onChange={(e) => setSelectedJob(e.target.value)} required>
            <option value="">Select Job...</option>
            {jobs.map((j) => <option key={j.id} value={j.id}>{j.job_role} — {j.recruiter_company || j.recruiter_name}</option>)}
          </select>
        </div>
        <div>
          <label className="block text-xs text-slate-400 mb-1">AI Provider</label>
          <select className="input-field" value={aiProvider} onChange={(e) => setAiProvider(e.target.value)}>
            <option value="">Default (Configured)</option>
            <option value="gemini">Google Gemini</option>
            <option value="groq">Groq</option>
            <option value="openrouter">OpenRouter</option>
            <option value="mock">Local Deterministic (Offline)</option>
          </select>
        </div>
        <button type="submit" disabled={busy} className="btn-primary">
          <Sparkles className="w-4 h-4" /> {busy ? 'Customizing...' : 'Customize & Generate PDF'}
        </button>
      </form>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Saved Customized Resumes List */}
        <div className="lg:col-span-4 glass-card p-4 space-y-2 max-h-[680px] overflow-y-auto">
          <h2 className="text-sm font-semibold text-white mb-2">Customized Resumes</h2>
          {resumes.length === 0 && <p className="text-xs text-slate-500">No customized resumes generated yet.</p>}
          {resumes.map((r) => (
            <button
              key={r.id}
              onClick={() => setActiveResume(r)}
              className={`w-full text-left p-3 rounded-lg border transition ${
                activeResume?.id === r.id
                  ? 'bg-indigo-500/15 border-indigo-500/40'
                  : 'bg-[#131922] border-slate-800 hover:border-slate-700'
              }`}
            >
              <div className="flex items-center justify-between gap-2">
                <div className="text-sm font-medium text-white truncate">{r.title}</div>
                <StatusBadge value={r.approval_status} />
              </div>
              <div className="text-xs text-slate-400 mt-1 flex items-center justify-between">
                <span>Match: {r.match_score}%</span>
                <span>{r.ai_provider} · {r.ai_model}</span>
              </div>
            </button>
          ))}
        </div>

        {/* Comparison & Approval Workspace */}
        <div className="lg:col-span-8 space-y-4">
          {!activeResume ? (
            <div className="glass-card p-10 text-center text-slate-500 text-sm">
              Select or generate a customized resume to inspect side-by-side comparison and approve.
            </div>
          ) : (
            <div className="glass-card p-5 space-y-5">
              <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-800 pb-4">
                <div>
                  <div className="flex items-center gap-2">
                    <h2 className="text-base font-semibold text-white">{activeResume.title}</h2>
                    <StatusBadge value={activeResume.approval_status} />
                  </div>
                  <p className="text-xs text-slate-400 mt-1">
                    Match Score: <span className="text-indigo-300 font-semibold">{activeResume.match_score}%</span> ·
                    Provider: {activeResume.ai_provider} ({activeResume.ai_model})
                  </p>
                </div>
                <div className="flex flex-wrap gap-2">
                  {activeResume.docx_path && (
                    <a href={resumesApi.docxUrl(activeResume.id)} className="btn-secondary text-xs px-3 py-1.5">
                      <Download className="w-3.5 h-3.5" /> DOCX
                    </a>
                  )}
                  {activeResume.pdf_path && (
                    <>
                      <a href={resumesApi.pdfUrl(activeResume.id, true)} target="_blank" rel="noreferrer" className="btn-secondary text-xs px-3 py-1.5">
                        <Eye className="w-3.5 h-3.5" /> Preview PDF
                      </a>
                      <a href={resumesApi.pdfUrl(activeResume.id, false)} className="btn-secondary text-xs px-3 py-1.5">
                        <FileText className="w-3.5 h-3.5" /> Download PDF
                      </a>
                    </>
                  )}
                  <button onClick={() => handleApprove(true)} className="btn-primary text-xs px-3 py-1.5">
                    <Check className="w-3.5 h-3.5" /> Approve
                  </button>
                  <button onClick={() => handleApprove(false)} className="btn-danger text-xs px-3 py-1.5">
                    <X className="w-3.5 h-3.5" /> Reject
                  </button>
                </div>
              </div>

              {activeResume.validation_warnings?.length > 0 && (
                <div className="p-3 rounded-lg bg-amber-500/10 border border-amber-500/30 text-xs text-amber-200 flex items-start gap-2">
                  <ShieldAlert className="w-4 h-4 shrink-0 mt-0.5" />
                  <div>{activeResume.validation_warnings.join(' ')}</div>
                </div>
              )}

              {/* Keywords Match */}
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
                <div className="bg-[#131922] p-3 rounded-lg border border-slate-800">
                  <div className="text-emerald-400 font-semibold mb-1.5">Matched Verified Keywords</div>
                  <div className="flex flex-wrap gap-1">
                    {(activeResume.matched_keywords || []).map((k) => (
                      <span key={k} className="px-2 py-0.5 rounded bg-emerald-500/15 text-emerald-300">{k}</span>
                    ))}
                  </div>
                </div>
                <div className="bg-[#131922] p-3 rounded-lg border border-slate-800">
                  <div className="text-amber-400 font-semibold mb-1.5">Missing JD Keywords (Not Fabricated)</div>
                  <div className="flex flex-wrap gap-1">
                    {(activeResume.missing_keywords || []).length === 0 ? (
                      <span className="text-slate-500">None</span>
                    ) : (
                      activeResume.missing_keywords.map((k) => (
                        <span key={k} className="px-2 py-0.5 rounded bg-amber-500/15 text-amber-300">{k}</span>
                      ))
                    )}
                  </div>
                </div>
              </div>

              {/* Side-by-Side Comparison */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="bg-[#131922] p-4 rounded-lg border border-slate-800 space-y-2">
                  <h3 className="text-xs font-semibold uppercase text-slate-400">Original Resume</h3>
                  <div className="text-xs text-slate-300 whitespace-pre-wrap max-h-80 overflow-y-auto leading-relaxed">
                    {activeResume.original_text || activeResume.parsed_sections?.summary || 'No original text extracted.'}
                  </div>
                </div>
                <div className="bg-[#131922] p-4 rounded-lg border border-indigo-500/30 space-y-3">
                  <h3 className="text-xs font-semibold uppercase text-indigo-300">Customized Resume (Tailored)</h3>
                  <div className="text-xs text-slate-200 space-y-3 max-h-80 overflow-y-auto">
                    <div>
                      <div className="text-slate-400 font-semibold mb-0.5">Summary</div>
                      <p>{activeResume.customized_data?.rewritten_summary}</p>
                    </div>
                    <div>
                      <div className="text-slate-400 font-semibold mb-0.5">Prioritized Verified Skills</div>
                      <p>{(activeResume.customized_data?.rewritten_skills || []).join(', ')}</p>
                    </div>
                    {(activeResume.customized_data?.recommendations || []).length > 0 && (
                      <div>
                        <div className="text-slate-400 font-semibold mb-0.5">AI Recommendations</div>
                        <ul className="list-disc pl-4 space-y-1 text-slate-300">
                          {activeResume.customized_data.recommendations.map((rec, i) => <li key={i}>{rec}</li>)}
                        </ul>
                      </div>
                    )}
                  </div>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
