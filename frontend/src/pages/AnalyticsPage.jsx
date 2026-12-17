import React, { useEffect, useState } from 'react'
import { Download, FileCode } from 'lucide-react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { analyticsApi, candidatesApi } from '../services/api'
import { AlertBanner, PageHeader } from '../components/UI'

export default function AnalyticsPage() {
  const [data, setData] = useState(null)
  const [candidates, setCandidates] = useState([])
  const [candidateId, setCandidateId] = useState('')
  const [startDate, setStartDate] = useState('')
  const [endDate, setEndDate] = useState('')

  const buildParams = () => {
    const p = {}
    if (candidateId) p.candidate_id = candidateId
    if (startDate) p.start_date = new Date(startDate).toISOString()
    if (endDate) p.end_date = new Date(endDate).toISOString()
    return p
  }

  const load = async () => {
    const [ov, cands] = await Promise.all([
      analyticsApi.overview(buildParams()),
      candidatesApi.list(),
    ])
    setData(ov)
    setCandidates(cands)
  }

  useEffect(() => {
    load()
  }, [])

  const k = data?.kpis || {}

  return (
    <div>
      <PageHeader
        title="Analytics & Reports"
        subtitle="Candidate-wise and role-wise outreach performance, reply rates, and downloadable reports."
        actions={
          <>
            <a href={analyticsApi.csvReportUrl(buildParams())} className="btn-secondary">
              <Download className="w-4 h-4" /> Download CSV Report
            </a>
            <a href={analyticsApi.htmlReportUrl(buildParams())} target="_blank" rel="noreferrer" className="btn-primary">
              <FileCode className="w-4 h-4" /> HTML Report
            </a>
          </>
        }
      />

      {k.has_demo_data && (
        <AlertBanner type="warning" message="Report includes clearly labelled (DEMO) records." />
      )}

      {/* Filters */}
      <div className="glass-card p-4 mb-6 flex flex-wrap gap-3 items-end">
        <div>
          <label className="block text-xs text-slate-400 mb-1">Candidate</label>
          <select className="input-field w-52" value={candidateId} onChange={(e) => setCandidateId(e.target.value)}>
            <option value="">All Candidates</option>
            {candidates.map((c) => <option key={c.id} value={c.id}>{c.full_name}</option>)}
          </select>
        </div>
        <div>
          <label className="block text-xs text-slate-400 mb-1">From Date</label>
          <input type="date" className="input-field" value={startDate} onChange={(e) => setStartDate(e.target.value)} />
        </div>
        <div>
          <label className="block text-xs text-slate-400 mb-1">To Date</label>
          <input type="date" className="input-field" value={endDate} onChange={(e) => setEndDate(e.target.value)} />
        </div>
        <button onClick={load} className="btn-primary">Apply Filters</button>
      </div>

      {/* Summary Stats */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 mb-6">
        <div className="glass-card p-4">
          <div className="text-xs text-slate-400">Leads Imported</div>
          <div className="text-2xl font-semibold text-white mt-1">{data?.total_leads_imported ?? 0}</div>
        </div>
        <div className="glass-card p-4">
          <div className="text-xs text-slate-400">Qualified Recruiters</div>
          <div className="text-2xl font-semibold text-white mt-1">{data?.qualified_recruiters ?? 0}</div>
        </div>
        <div className="glass-card p-4">
          <div className="text-xs text-slate-400">Reply Rate</div>
          <div className="text-2xl font-semibold text-emerald-400 mt-1">{k.reply_rate ?? 0}%</div>
        </div>
        <div className="glass-card p-4">
          <div className="text-xs text-slate-400">Delivery Success Rate</div>
          <div className="text-2xl font-semibold text-indigo-300 mt-1">{data?.outreach_success_rate ?? 0}%</div>
        </div>
      </div>

      {/* Role Performance Chart */}
      <div className="glass-card p-5 mb-6">
        <h2 className="text-sm font-semibold text-white mb-4">Role-wise Outreach vs Replies</h2>
        <div className="h-64">
          {data?.role_performance?.length ? (
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.role_performance}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="role" stroke="#64748b" fontSize={11} />
                <YAxis stroke="#64748b" fontSize={11} allowDecimals={false} />
                <Tooltip contentStyle={{ backgroundColor: '#0d1117', borderColor: '#334155', fontSize: 12 }} />
                <Legend />
                <Bar dataKey="emails_sent" name="Sent" fill="#6366f1" radius={[4, 4, 0, 0]} />
                <Bar dataKey="replies_received" name="Replies" fill="#10b981" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <div className="h-full flex items-center justify-center text-sm text-slate-500">No role analytics available yet.</div>
          )}
        </div>
      </div>

      {/* Tables */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="glass-card overflow-hidden">
          <div className="px-5 py-3 border-b border-slate-800 text-sm font-semibold text-white">Candidate Performance</div>
          <table className="w-full text-left text-xs">
            <thead className="bg-[#131922] text-slate-400">
              <tr>
                <th className="p-3">Candidate</th>
                <th className="p-3">Opps</th>
                <th className="p-3">Sent</th>
                <th className="p-3">Replies</th>
                <th className="p-3">Reply Rate</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800">
              {(data?.candidate_performance || []).map((c) => (
                <tr key={c.candidate_id}>
                  <td className="p-3 font-medium text-white">{c.candidate_name}</td>
                  <td className="p-3">{c.opportunities}</td>
                  <td className="p-3">{c.emails_sent}</td>
                  <td className="p-3">{c.replies_received}</td>
                  <td className="p-3 text-emerald-400">{c.reply_rate}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div className="glass-card overflow-hidden">
          <div className="px-5 py-3 border-b border-slate-800 text-sm font-semibold text-white">Role Performance</div>
          <table className="w-full text-left text-xs">
            <thead className="bg-[#131922] text-slate-400">
              <tr>
                <th className="p-3">Role</th>
                <th className="p-3">Opps</th>
                <th className="p-3">Sent</th>
                <th className="p-3">Replies</th>
                <th className="p-3">Reply Rate</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800">
              {(data?.role_performance || []).map((r) => (
                <tr key={r.role}>
                  <td className="p-3 font-medium text-white">{r.role}</td>
                  <td className="p-3">{r.opportunities}</td>
                  <td className="p-3">{r.emails_sent}</td>
                  <td className="p-3">{r.replies_received}</td>
                  <td className="p-3 text-emerald-400">{r.reply_rate}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
