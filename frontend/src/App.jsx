import React, { useState } from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { ShieldCheck } from 'lucide-react'
import { AuthProvider, useAuth } from './context/AuthContext'
import DashboardLayout from './layouts/DashboardLayout'
import AISettingsPage from './pages/AISettingsPage'
import AnalyticsPage from './pages/AnalyticsPage'
import AppSettingsPage from './pages/AppSettingsPage'
import CandidatesPage from './pages/CandidatesPage'
import DashboardPage from './pages/DashboardPage'
import EmailCampaignsPage from './pages/EmailCampaignsPage'
import FollowUpsPage from './pages/FollowUpsPage'
import JobsPage from './pages/JobsPage'
import RecruitersPage from './pages/RecruitersPage'
import RepliesPage from './pages/RepliesPage'
import ResumeCustomizerPage from './pages/ResumeCustomizerPage'

function LoginScreen() {
  const { login } = useAuth()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')

  const submit = async (e) => {
    e.preventDefault()
    setError('')
    try {
      await login(email, password)
    } catch (err) {
      setError(err.response?.data?.detail || 'Login failed')
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-[#090b10] p-4">
      <form onSubmit={submit} className="glass-card p-8 w-full max-w-md space-y-4">
        <div className="flex items-center gap-2.5">
          <div className="w-9 h-9 rounded-lg bg-indigo-600 flex items-center justify-center">
            <ShieldCheck className="w-5 h-5 text-white" />
          </div>
          <div>
            <h1 className="text-lg font-semibold text-white">C2C Pulse Sign In</h1>
            <p className="text-xs text-slate-400">Protected Workspace</p>
          </div>
        </div>
        {error && <div className="text-xs text-rose-300 bg-rose-500/10 border border-rose-500/30 p-2.5 rounded">{error}</div>}
        <div>
          <label className="block text-xs text-slate-400 mb-1">Email</label>
          <input type="email" required className="input-field" value={email} onChange={(e) => setEmail(e.target.value)} />
        </div>
        <div>
          <label className="block text-xs text-slate-400 mb-1">Password</label>
          <input type="password" required className="input-field" value={password} onChange={(e) => setPassword(e.target.value)} />
        </div>
        <button type="submit" className="btn-primary w-full">Sign In</button>
      </form>
    </div>
  )
}

function AppRoutes() {
  const { loading, authEnabled, authenticated } = useAuth()
  if (loading) return <div className="min-h-screen flex items-center justify-center bg-[#090b10] text-slate-400 text-sm">Loading C2C Pulse...</div>
  if (authEnabled && !authenticated) return <LoginScreen />

  return (
    <DashboardLayout>
      <Routes>
        <Route path="/" element={<DashboardPage />} />
        <Route path="/candidates" element={<CandidatesPage />} />
        <Route path="/recruiters" element={<RecruitersPage />} />
        <Route path="/jobs" element={<JobsPage />} />
        <Route path="/resumes" element={<ResumeCustomizerPage />} />
        <Route path="/campaigns" element={<EmailCampaignsPage />} />
        <Route path="/followups" element={<FollowUpsPage />} />
        <Route path="/replies" element={<RepliesPage />} />
        <Route path="/analytics" element={<AnalyticsPage />} />
        <Route path="/ai-settings" element={<AISettingsPage />} />
        <Route path="/app-settings" element={<AppSettingsPage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </DashboardLayout>
  )
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <AppRoutes />
      </BrowserRouter>
    </AuthProvider>
  )
}
