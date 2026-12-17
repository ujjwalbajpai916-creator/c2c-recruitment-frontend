import React, { useEffect, useState } from 'react'
import { HardDrive, Plus, Save, Shield, Trash2 } from 'lucide-react'
import { settingsApi } from '../services/api'
import { AlertBanner, PageHeader } from '../components/UI'

export default function AppSettingsPage() {
  const [form, setForm] = useState(null)
  const [oauthStatus, setOauthStatus] = useState(null)
  const [rules, setRules] = useState([])
  const [auditLogs, setAuditLogs] = useState([])
  const [newRule, setNewRule] = useState({ rule_type: 'target_role', pattern: '', description: '' })
  const [msg, setMsg] = useState(null)

  const load = async () => {
    const [appCfg, oauth, flt, audits] = await Promise.all([
      settingsApi.getApp(),
      settingsApi.gmailOAuthStatus(),
      settingsApi.listFilterRules(),
      settingsApi.auditLogs(),
    ])
    setForm({ ...appCfg, smtp_password: '', imap_password: '' })
    setOauthStatus(oauth)
    setRules(flt)
    setAuditLogs(audits)
  }

  useEffect(() => {
    load()
  }, [])

  const handleSave = async (e) => {
    e.preventDefault()
    const payload = { ...form }
    if (!payload.smtp_password) delete payload.smtp_password
    if (!payload.imap_password) delete payload.imap_password
    delete payload.smtp_password_masked
    delete payload.imap_password_masked
    try {
      await settingsApi.updateApp(payload)
      setMsg({ type: 'success', text: 'Application & email settings saved.' })
      await load()
    } catch (err) {
      setMsg({ type: 'error', text: err.response?.data?.detail || 'Save failed' })
    }
  }

  const handleAddRule = async (e) => {
    e.preventDefault()
    if (!newRule.pattern.trim()) return
    await settingsApi.createFilterRule(newRule)
    setNewRule({ rule_type: 'target_role', pattern: '', description: '' })
    await load()
  }

  const handleBackup = async () => {
    try {
      const res = await settingsApi.backup()
      setMsg({ type: 'success', text: `Database backup created: ${res.file}` })
      await load()
    } catch (err) {
      setMsg({ type: 'error', text: err.response?.data?.detail || 'Backup failed' })
    }
  }

  if (!form) return <div className="text-sm text-slate-400">Loading settings...</div>

  return (
    <div className="space-y-8">
      <PageHeader
        title="Application Settings"
        subtitle="Email transport (Gmail OAuth 2.0 / SMTP / IMAP), compliance rate limits, filter rules, and backups."
        actions={
          <button onClick={handleBackup} className="btn-secondary">
            <HardDrive className="w-4 h-4" /> Backup Database
          </button>
        }
      />

      {msg && <AlertBanner type={msg.type} message={msg.text} onClose={() => setMsg(null)} />}

      <form onSubmit={handleSave} className="space-y-6">
        {/* Email Transport */}
        <div className="glass-card p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-sm font-semibold text-white">Email & Gmail Integration</h2>
            {oauthStatus && (
              <span className={`text-xs px-2 py-0.5 rounded border ${oauthStatus.ready ? 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30' : 'bg-slate-800 text-slate-400 border-slate-700'}`}>
                Gmail OAuth: {oauthStatus.ready ? 'Ready' : 'Token/Credentials Not Configured'}
              </span>
            )}
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <div>
              <label className="block text-xs text-slate-400 mb-1">Transport Mode</label>
              <select className="input-field" value={form.email_transport_mode} onChange={(e) => setForm({ ...form, email_transport_mode: e.target.value })}>
                <option value="smtp">SMTP (Gmail App Password / Relay)</option>
                <option value="gmail_oauth">Gmail API (OAuth 2.0)</option>
                <option value="mock">Mock Transport (Sandbox Testing)</option>
              </select>
            </div>
            <div>
              <label className="block text-xs text-slate-400 mb-1">Sender Display Name</label>
              <input className="input-field" value={form.sender_name} onChange={(e) => setForm({ ...form, sender_name: e.target.value })} />
            </div>
            <div>
              <label className="block text-xs text-slate-400 mb-1">Sender Email</label>
              <input className="input-field" value={form.sender_email} onChange={(e) => setForm({ ...form, sender_email: e.target.value })} />
            </div>
            <div>
              <label className="block text-xs text-slate-400 mb-1">SMTP Host & Port</label>
              <div className="flex gap-2">
                <input className="input-field" value={form.smtp_host} onChange={(e) => setForm({ ...form, smtp_host: e.target.value })} />
                <input type="number" className="input-field w-24" value={form.smtp_port} onChange={(e) => setForm({ ...form, smtp_port: Number(e.target.value) })} />
              </div>
            </div>
            <div>
              <label className="block text-xs text-slate-400 mb-1">SMTP Username</label>
              <input className="input-field" value={form.smtp_username} onChange={(e) => setForm({ ...form, smtp_username: e.target.value })} />
            </div>
            <div>
              <label className="block text-xs text-slate-400 mb-1">SMTP Password (Masked: {form.smtp_password_masked || 'none'})</label>
              <input type="password" className="input-field" placeholder="Enter new password..." value={form.smtp_password} onChange={(e) => setForm({ ...form, smtp_password: e.target.value })} />
            </div>
            <div>
              <label className="block text-xs text-slate-400 mb-1">IMAP Host & Port</label>
              <div className="flex gap-2">
                <input className="input-field" value={form.imap_host} onChange={(e) => setForm({ ...form, imap_host: e.target.value })} />
                <input type="number" className="input-field w-24" value={form.imap_port} onChange={(e) => setForm({ ...form, imap_port: Number(e.target.value) })} />
              </div>
            </div>
            <div>
              <label className="block text-xs text-slate-400 mb-1">IMAP Username</label>
              <input className="input-field" value={form.imap_username} onChange={(e) => setForm({ ...form, imap_username: e.target.value })} />
            </div>
            <div>
              <label className="block text-xs text-slate-400 mb-1">IMAP Password (Masked: {form.imap_password_masked || 'none'})</label>
              <input type="password" className="input-field" placeholder="Enter new password..." value={form.imap_password} onChange={(e) => setForm({ ...form, imap_password: e.target.value })} />
            </div>
          </div>
        </div>

        {/* Compliance & Rate Limits */}
        <div className="glass-card p-5 space-y-4">
          <h2 className="text-sm font-semibold text-white flex items-center gap-2">
            <Shield className="w-4 h-4 text-emerald-400" /> Compliance, Follow-up & Sending Limits
          </h2>
          <div className="grid grid-cols-1 sm:grid-cols-5 gap-3">
            <div>
              <label className="block text-xs text-slate-400 mb-1">Daily Email Limit</label>
              <input type="number" className="input-field" value={form.daily_email_limit} onChange={(e) => setForm({ ...form, daily_email_limit: Number(e.target.value) })} />
            </div>
            <div>
              <label className="block text-xs text-slate-400 mb-1">Hourly Email Limit</label>
              <input type="number" className="input-field" value={form.hourly_email_limit} onChange={(e) => setForm({ ...form, hourly_email_limit: Number(e.target.value) })} />
            </div>
            <div>
              <label className="block text-xs text-slate-400 mb-1">Min Gap (seconds)</label>
              <input type="number" className="input-field" value={form.min_seconds_between_emails} onChange={(e) => setForm({ ...form, min_seconds_between_emails: Number(e.target.value) })} />
            </div>
            <div>
              <label className="block text-xs text-slate-400 mb-1">Follow-up Interval (days)</label>
              <input type="number" className="input-field" value={form.default_follow_up_days} onChange={(e) => setForm({ ...form, default_follow_up_days: Number(e.target.value) })} />
            </div>
            <div>
              <label className="block text-xs text-slate-400 mb-1">Max Follow-ups / Thread</label>
              <input type="number" className="input-field" value={form.max_follow_ups_per_outreach} onChange={(e) => setForm({ ...form, max_follow_ups_per_outreach: Number(e.target.value) })} />
            </div>
          </div>
          <div className="flex flex-wrap gap-6 text-xs text-slate-300 pt-1">
            <label className="flex items-center gap-2">
              <input type="checkbox" checked={form.require_human_approval_before_send} onChange={(e) => setForm({ ...form, require_human_approval_before_send: e.target.checked })} />
              Require explicit human approval before sending
            </label>
            <label className="flex items-center gap-2">
              <input type="checkbox" checked={form.auto_respect_opt_out} onChange={(e) => setForm({ ...form, auto_respect_opt_out: e.target.checked })} />
              Automatically suppress recruiters who reply with opt-out
            </label>
            <label className="flex items-center gap-2">
              <input type="checkbox" checked={form.auth_enabled} onChange={(e) => setForm({ ...form, auth_enabled: e.target.checked })} />
              Enforce JWT multi-user login
            </label>
          </div>
        </div>

        <div className="flex justify-end">
          <button type="submit" className="btn-primary">
            <Save className="w-4 h-4" /> Save Application Settings
          </button>
        </div>
      </form>

      {/* Configurable Job & Location Filter Rules */}
      <div className="glass-card p-5 space-y-4">
        <h2 className="text-sm font-semibold text-white">Configurable Job & Lead Filter Rules</h2>
        <form onSubmit={handleAddRule} className="flex flex-wrap gap-2">
          <select className="input-field w-48" value={newRule.rule_type} onChange={(e) => setNewRule({ ...newRule, rule_type: e.target.value })}>
            <option value="target_role">Target Role</option>
            <option value="target_location">Target Location</option>
            <option value="exclusion_keyword">Exclusion Keyword</option>
          </select>
          <input className="input-field flex-1 min-w-[200px]" placeholder="Keyword or pattern..." value={newRule.pattern} onChange={(e) => setNewRule({ ...newRule, pattern: e.target.value })} />
          <input className="input-field flex-1 min-w-[200px]" placeholder="Description (optional)" value={newRule.description} onChange={(e) => setNewRule({ ...newRule, description: e.target.value })} />
          <button type="submit" className="btn-primary"><Plus className="w-4 h-4" /> Add Rule</button>
        </form>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {['target_role', 'target_location', 'exclusion_keyword'].map((rtype) => (
            <div key={rtype} className="bg-[#131922] p-3 rounded-lg border border-slate-800 space-y-2">
              <div className="text-xs font-semibold uppercase text-slate-400">{rtype.replace('_', ' ')}</div>
              {rules.filter((r) => r.rule_type === rtype).map((r) => (
                <div key={r.id} className="flex items-center justify-between text-xs bg-[#0d1117] px-2.5 py-1.5 rounded border border-slate-800">
                  <label className="flex items-center gap-2 cursor-pointer">
                    <input type="checkbox" checked={r.is_active} onChange={async () => { await settingsApi.toggleFilterRule(r.id); load() }} />
                    <span className={r.is_active ? 'text-slate-200' : 'text-slate-500 line-through'}>{r.pattern}</span>
                  </label>
                  <button onClick={async () => { await settingsApi.deleteFilterRule(r.id); load() }} className="text-slate-500 hover:text-rose-400">
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                </div>
              ))}
            </div>
          ))}
        </div>
      </div>

      {/* Audit Logs */}
      <div className="glass-card overflow-hidden">
        <div className="px-5 py-3 border-b border-slate-800 text-sm font-semibold text-white">Recent Audit Trail</div>
        <div className="max-h-72 overflow-y-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-[#131922] text-slate-400 sticky top-0">
              <tr>
                <th className="p-3">Timestamp</th>
                <th className="p-3">Actor</th>
                <th className="p-3">Action</th>
                <th className="p-3">Entity</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800">
              {auditLogs.map((a) => (
                <tr key={a.id}>
                  <td className="p-3 text-slate-400">{new Date(a.created_at).toLocaleString()}</td>
                  <td className="p-3 text-slate-200">{a.actor}</td>
                  <td className="p-3 text-indigo-300 font-medium">{a.action}</td>
                  <td className="p-3 text-slate-400">{a.entity_type} {a.entity_id ? `#${a.entity_id}` : ''}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
