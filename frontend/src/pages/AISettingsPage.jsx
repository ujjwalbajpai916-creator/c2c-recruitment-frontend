import React, { useEffect, useState } from 'react'
import { Activity, CheckCircle2, Save, Zap } from 'lucide-react'
import { settingsApi } from '../services/api'
import { AlertBanner, PageHeader, StatusBadge } from '../components/UI'

export default function AISettingsPage() {
  const [config, setConfig] = useState(null)
  const [usage, setUsage] = useState([])
  const [form, setForm] = useState({})
  const [msg, setMsg] = useState(null)

  const load = async () => {
    const [cfg, logs] = await Promise.all([settingsApi.getAi(), settingsApi.aiUsage()])
    setConfig(cfg)
    setUsage(logs)
    setForm({
      default_ai_provider: cfg.default_ai_provider,
      gemini_api_key: '',
      gemini_model: cfg.gemini_model,
      groq_api_key: '',
      groq_model: cfg.groq_model,
      openrouter_api_key: '',
      openrouter_model: cfg.openrouter_model,
      ai_timeout_seconds: cfg.ai_timeout_seconds,
      ai_max_retries: cfg.ai_max_retries,
      enable_ai_fallback: cfg.enable_ai_fallback,
      allow_mock_ai_when_unconfigured: cfg.allow_mock_ai_when_unconfigured,
    })
  }

  useEffect(() => {
    load()
  }, [])

  const handleSave = async (e) => {
    e.preventDefault()
    const payload = { ...form }
    if (!payload.gemini_api_key) delete payload.gemini_api_key
    if (!payload.groq_api_key) delete payload.groq_api_key
    if (!payload.openrouter_api_key) delete payload.openrouter_api_key
    try {
      await settingsApi.updateAi(payload)
      setMsg({ type: 'success', text: 'AI provider settings saved securely (keys encrypted at rest).' })
      await load()
    } catch (err) {
      setMsg({ type: 'error', text: err.response?.data?.detail || 'Save failed' })
    }
  }

  const handleTest = async (provider, model) => {
    try {
      const res = await settingsApi.testAi(provider, model)
      setMsg({ type: 'success', text: `${provider} connected (${res.model}) in ${res.latency_ms}ms.` })
      await load()
    } catch (err) {
      setMsg({ type: 'error', text: err.response?.data?.detail || `${provider} test failed` })
      await load()
    }
  }

  if (!config) return <div className="text-sm text-slate-400">Loading AI configuration...</div>

  return (
    <div>
      <PageHeader
        title="AI Provider Settings"
        subtitle="Configure Gemini, Groq, and OpenRouter models with encrypted API keys, retries, and automatic fallback."
      />

      {msg && <AlertBanner type={msg.type} message={msg.text} onClose={() => setMsg(null)} />}

      <form onSubmit={handleSave} className="space-y-6 mb-8">
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
          {/* Gemini */}
          <div className="glass-card p-5 space-y-3">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-semibold text-white">Google Gemini (Primary)</h3>
              {config.gemini_configured && <CheckCircle2 className="w-4 h-4 text-emerald-400" />}
            </div>
            <div className="text-xs text-slate-400">Current Key: {config.gemini_key_masked || 'Not set'}</div>
            <input
              type="password"
              className="input-field"
              placeholder="Enter new Gemini API key..."
              value={form.gemini_api_key || ''}
              onChange={(e) => setForm({ ...form, gemini_api_key: e.target.value })}
            />
            <input
              className="input-field"
              placeholder="Model (e.g. gemini-2.5-flash)"
              value={form.gemini_model || ''}
              onChange={(e) => setForm({ ...form, gemini_model: e.target.value })}
            />
            <button type="button" onClick={() => handleTest('gemini', form.gemini_model)} className="btn-secondary w-full text-xs">
              <Zap className="w-3.5 h-3.5" /> Test Gemini
            </button>
          </div>

          {/* Groq */}
          <div className="glass-card p-5 space-y-3">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-semibold text-white">Groq (Secondary)</h3>
              {config.groq_configured && <CheckCircle2 className="w-4 h-4 text-emerald-400" />}
            </div>
            <div className="text-xs text-slate-400">Current Key: {config.groq_key_masked || 'Not set'}</div>
            <input
              type="password"
              className="input-field"
              placeholder="Enter new Groq API key..."
              value={form.groq_api_key || ''}
              onChange={(e) => setForm({ ...form, groq_api_key: e.target.value })}
            />
            <input
              className="input-field"
              placeholder="Model (e.g. llama-3.3-70b-versatile)"
              value={form.groq_model || ''}
              onChange={(e) => setForm({ ...form, groq_model: e.target.value })}
            />
            <button type="button" onClick={() => handleTest('groq', form.groq_model)} className="btn-secondary w-full text-xs">
              <Zap className="w-3.5 h-3.5" /> Test Groq
            </button>
          </div>

          {/* OpenRouter */}
          <div className="glass-card p-5 space-y-3">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-semibold text-white">OpenRouter (Alternative)</h3>
              {config.openrouter_configured && <CheckCircle2 className="w-4 h-4 text-emerald-400" />}
            </div>
            <div className="text-xs text-slate-400">Current Key: {config.openrouter_key_masked || 'Not set'}</div>
            <input
              type="password"
              className="input-field"
              placeholder="Enter new OpenRouter API key..."
              value={form.openrouter_api_key || ''}
              onChange={(e) => setForm({ ...form, openrouter_api_key: e.target.value })}
            />
            <input
              className="input-field"
              placeholder="Model (e.g. google/gemini-2.5-flash)"
              value={form.openrouter_model || ''}
              onChange={(e) => setForm({ ...form, openrouter_model: e.target.value })}
            />
            <button type="button" onClick={() => handleTest('openrouter', form.openrouter_model)} className="btn-secondary w-full text-xs">
              <Zap className="w-3.5 h-3.5" /> Test OpenRouter
            </button>
          </div>
        </div>

        {/* Orchestration Controls */}
        <div className="glass-card p-5 grid grid-cols-1 sm:grid-cols-4 gap-4 items-end">
          <div>
            <label className="block text-xs text-slate-400 mb-1">Default AI Provider</label>
            <select className="input-field" value={form.default_ai_provider} onChange={(e) => setForm({ ...form, default_ai_provider: e.target.value })}>
              <option value="gemini">Gemini</option>
              <option value="groq">Groq</option>
              <option value="openrouter">OpenRouter</option>
              <option value="mock">Mock (Local Testing)</option>
            </select>
          </div>
          <div>
            <label className="block text-xs text-slate-400 mb-1">Timeout (seconds)</label>
            <input type="number" className="input-field" value={form.ai_timeout_seconds} onChange={(e) => setForm({ ...form, ai_timeout_seconds: Number(e.target.value) })} />
          </div>
          <div>
            <label className="block text-xs text-slate-400 mb-1">Max Retries</label>
            <input type="number" className="input-field" value={form.ai_max_retries} onChange={(e) => setForm({ ...form, ai_max_retries: Number(e.target.value) })} />
          </div>
          <div className="space-y-2 text-xs">
            <label className="flex items-center gap-2 text-slate-300">
              <input type="checkbox" checked={!!form.enable_ai_fallback} onChange={(e) => setForm({ ...form, enable_ai_fallback: e.target.checked })} />
              Enable automatic provider fallback
            </label>
            <label className="flex items-center gap-2 text-slate-300">
              <input type="checkbox" checked={!!form.allow_mock_ai_when_unconfigured} onChange={(e) => setForm({ ...form, allow_mock_ai_when_unconfigured: e.target.checked })} />
              Allow local mock fallback if unconfigured
            </label>
          </div>
        </div>

        <div className="flex justify-end">
          <button type="submit" className="btn-primary">
            <Save className="w-4 h-4" /> Save AI Settings
          </button>
        </div>
      </form>

      {/* Token Usage Logs */}
      <div className="glass-card overflow-hidden">
        <div className="px-5 py-3 border-b border-slate-800 flex items-center gap-2 text-sm font-semibold text-white">
          <Activity className="w-4 h-4 text-indigo-400" /> AI Token & Latency Log
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-[#131922] text-slate-400">
              <tr>
                <th className="p-3">Time</th>
                <th className="p-3">Provider / Model</th>
                <th className="p-3">Operation</th>
                <th className="p-3">Tokens (P/C/Total)</th>
                <th className="p-3">Latency</th>
                <th className="p-3">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800">
              {usage.length === 0 && (
                <tr><td colSpan={6} className="p-6 text-center text-slate-500">No AI calls logged yet.</td></tr>
              )}
              {usage.map((u) => (
                <tr key={u.id}>
                  <td className="p-3 text-slate-400">{new Date(u.created_at).toLocaleString()}</td>
                  <td className="p-3 text-white">{u.provider} · {u.model}</td>
                  <td className="p-3 text-slate-300">{u.operation}</td>
                  <td className="p-3 text-slate-300">{u.prompt_tokens} / {u.completion_tokens} / <b>{u.total_tokens}</b></td>
                  <td className="p-3 text-slate-300">{u.latency_ms} ms</td>
                  <td className="p-3"><StatusBadge value={u.success ? 'approved' : 'failed'} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
