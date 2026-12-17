import React, { useEffect, useState } from 'react'
import {
  Briefcase,
  Clock3,
  Database,
  Inbox,
  Mail,
  RefreshCw,
  Trash2,
  UserCheck,
  Users,
} from 'lucide-react'
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import {
  analyticsApi,
  followupsApi,
  outreachApi,
  recruitersApi,
  settingsApi,
} from '../services/api'
import { AlertBanner, PageHeader, StatusBadge } from '../components/UI'

export default function DashboardPage() {
  const [overview, setOverview] = useState(null)
  const [recentRecruiters, setRecentRecruiters] = useState([])
  const [recentOutreach, setRecentOutreach] = useState([])
  const [pendingFollowups, setPendingFollowups] = useState([])
  const [loading, setLoading] = useState(true)
  const [msg, setMsg] = useState(null)

  const loadData = async () => {
    setLoading(true)
    try {
      const [ov, recs, outs, fus] = await Promise.all([
        analyticsApi.overview(),
        recruitersApi.list(),
        outreachApi.list(),
        followupsApi.list(),
      ])
      setOverview(ov)
      setRecentRecruiters(recs.slice(0, 5))
      setRecentOutreach(outs.slice(0, 5))
      setPendingFollowups(fus.filter((f) => ['pending', 'approved'].includes(f.status)).slice(0, 5))
    } catch (err) {
      setMsg({ type: 'error', text: err.response?.data?.detail || 'Failed to load dashboard data' })
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadData()
  }, [])

  const handleSeedDemo = async () => {
    try {
      const res = await settingsApi.seedDemo()
      setMsg({ type: 'success', text: res.message })
      await loadData()
    } catch (err) {
      setMsg({ type: 'error', text: err.response?.data?.detail || 'Failed to seed demo data' })
    }
  }

  const handleClearDemo = async () => {
    try {
      await settingsApi.clearDemo()
      setMsg({ type: 'info', text: 'Demo dataset cleared.' })
      await loadData()
    } catch (err) {
      setMsg({ type: 'error', text: err.response?.data?.detail || 'Failed to clear demo data' })
    }
  }

  const kpis = overview?.kpis || {}

  const kpiCards = [
    { label: 'Total Candidates', value: kpis.total_candidates ?? 0, icon: Users, color: 'text-indigo-400' },
    { label: 'Total Recruiters', value: kpis.total_recruiters ?? 0, icon: UserCheck, color: 'text-sky-400' },
    { label: 'Eligible Opportunities', value: kpis.eligible_opportunities ?? 0, icon: Briefcase, color: 'text-emerald-400' },
    { label: 'Emails Sent', value: kpis.emails_sent ?? 0, icon: Mail, color: 'text-violet-400' },
    { label: 'Replies Received', value: kpis.replies_received ?? 0, icon: Inbox, color: 'text-teal-400' },
    { label: 'Pending Follow-ups', value: kpis.pending_follow_ups ?? 0, icon: Clock3, color: 'text-amber-400' },
  ]

  return (
    <div>
      <PageHeader
        title="Command Center"
        subtitle="Real-time USA C2C outreach pipeline, compliance status, and response telemetry."
        actions={
          <>
            <button onClick={loadData} className="btn-secondary">
              <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} /> Refresh
            </button>
            {kpis.has_demo_data ? (
              <button onClick={handleClearDemo} className="btn-danger">
                <Trash2 className="w-4 h-4" /> Clear Demo Data
              </button>
            ) : (
              <button onClick={handleSeedDemo} className="btn-secondary">
                <Database className="w-4 h-4" /> Load Demo Dataset
              </button>
            )}
          </>
        }
      />

      {kpis.has_demo_data && (
        <AlertBanner
          type="warning"
          message="DEMO DATA ACTIVE: Records tagged (DEMO) are sample exploration data and are clearly separated from production workflows."
        />
      )}
      {msg && <AlertBanner type={msg.type} message={msg.text} onClose={() => setMsg(null)} />}

      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6 gap-4 mb-6">
        {kpiCards.map(({ label, value, icon: Icon, color }) => (
          <div key={label} className="glass-card p-4">
            <div className="flex items-center justify-between text-xs text-slate-400 mb-2">
              <span>{label}</span>
              <Icon className={`w-4 h-4 ${color}`} />
            </div>
            <div className="text-2xl font-semibold text-white">{value}</div>
          </div>
        ))}
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
        <div className="glass-card p-5">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-sm font-semibold text-white">Outreach Activity</h2>
            <span className="text-xs text-slate-400">Sent vs Replies</span>
          </div>
          <div className="h-64">
            {overview?.activity_series?.length ? (
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={overview.activity_series}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                  <XAxis dataKey="date" stroke="#64748b" fontSize={11} />
                  <YAxis stroke="#64748b" fontSize={11} allowDecimals={false} />
                  <Tooltip contentStyle={{ backgroundColor: '#0d1117', borderColor: '#334155', fontSize: 12 }} />
                  <Area type="monotone" dataKey="emails_sent" name="Emails Sent" stroke="#6366f1" fill="#6366f1" fillOpacity={0.2} />
                  <Area type="monotone" dataKey="replies_received" name="Replies" stroke="#10b981" fill="#10b981" fillOpacity={0.2} />
                </AreaChart>
              </ResponsiveContainer>
            ) : (
              <div className="h-full flex items-center justify-center text-sm text-slate-500">
                No outreach activity recorded yet.
              </div>
            )}
          </div>
        </div>

        <div className="glass-card p-5">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-sm font-semibold text-white">Reply Rate (%)</h2>
            <span className="text-xs text-emerald-400 font-medium">Overall: {kpis.reply_rate ?? 0}%</span>
          </div>
          <div className="h-64">
            {overview?.activity_series?.length ? (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={overview.activity_series}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                  <XAxis dataKey="date" stroke="#64748b" fontSize={11} />
                  <YAxis stroke="#64748b" fontSize={11} unit="%" />
                  <Tooltip contentStyle={{ backgroundColor: '#0d1117', borderColor: '#334155', fontSize: 12 }} />
                  <Bar dataKey="reply_rate" name="Reply Rate %" fill="#38bdf8" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <div className="h-full flex items-center justify-center text-sm text-slate-500">
                Reply rate chart populates as emails are sent.
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Tables & Reminders */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="glass-card p-5">
          <h2 className="text-sm font-semibold text-white mb-4">Recent Recruiters</h2>
          <div className="space-y-3">
            {recentRecruiters.length === 0 && <p className="text-xs text-slate-500">No recruiters added yet.</p>}
            {recentRecruiters.map((r) => (
              <div key={r.id} className="flex items-center justify-between border-b border-slate-800/70 pb-2.5 last:border-0">
                <div className="min-w-0">
                  <div className="text-sm font-medium text-slate-200 truncate">{r.recruiter_name}</div>
                  <div className="text-xs text-slate-400 truncate">{r.company || r.recruiter_email}</div>
                </div>
                <StatusBadge value={r.consent_status} />
              </div>
            ))}
          </div>
        </div>

        <div className="glass-card p-5">
          <h2 className="text-sm font-semibold text-white mb-4">Recent Email Activity</h2>
          <div className="space-y-3">
            {recentOutreach.length === 0 && <p className="text-xs text-slate-500">No email campaigns yet.</p>}
            {recentOutreach.map((o) => (
              <div key={o.id} className="flex items-center justify-between border-b border-slate-800/70 pb-2.5 last:border-0">
                <div className="min-w-0 pr-2">
                  <div className="text-sm font-medium text-slate-200 truncate">{o.subject}</div>
                  <div className="text-xs text-slate-400 truncate">{o.recruiter_email}</div>
                </div>
                <StatusBadge value={o.status} />
              </div>
            ))}
          </div>
        </div>

        <div className="glass-card p-5">
          <h2 className="text-sm font-semibold text-white mb-4">Follow-up Reminders</h2>
          <div className="space-y-3">
            {pendingFollowups.length === 0 && <p className="text-xs text-slate-500">No pending follow-ups.</p>}
            {pendingFollowups.map((f) => (
              <div key={f.id} className="flex items-center justify-between border-b border-slate-800/70 pb-2.5 last:border-0">
                <div className="min-w-0 pr-2">
                  <div className="text-sm font-medium text-slate-200 truncate">
                    #{f.sequence_number} — {f.recruiter_name || 'Recruiter'}
                  </div>
                  <div className="text-xs text-slate-400">
                    Due {new Date(f.scheduled_at).toLocaleDateString()}
                  </div>
                </div>
                <StatusBadge value={f.status} />
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}
