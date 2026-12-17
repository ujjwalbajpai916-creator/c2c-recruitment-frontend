import React from 'react'
import { X } from 'lucide-react'

const BADGE_STYLES = {
  approved: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30',
  sent: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30',
  Sent: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30',
  replied: 'bg-indigo-500/15 text-indigo-300 border-indigo-500/30',
  Replied: 'bg-indigo-500/15 text-indigo-300 border-indigo-500/30',
  qualified: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30',
  accepted: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30',
  consented: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30',
  pending: 'bg-amber-500/15 text-amber-300 border-amber-500/30',
  Pending: 'bg-amber-500/15 text-amber-300 border-amber-500/30',
  Draft: 'bg-slate-500/15 text-slate-300 border-slate-500/30',
  Approved: 'bg-sky-500/15 text-sky-300 border-sky-500/30',
  'Follow-up Due': 'bg-amber-500/15 text-amber-300 border-amber-500/30',
  excluded: 'bg-rose-500/15 text-rose-300 border-rose-500/30',
  rejected: 'bg-rose-500/15 text-rose-300 border-rose-500/30',
  Rejected: 'bg-rose-500/15 text-rose-300 border-rose-500/30',
  Failed: 'bg-rose-500/15 text-rose-300 border-rose-500/30',
  failed: 'bg-rose-500/15 text-rose-300 border-rose-500/30',
  opted_out: 'bg-rose-500/15 text-rose-300 border-rose-500/30',
  'Opted Out': 'bg-rose-500/15 text-rose-300 border-rose-500/30',
  suppressed: 'bg-rose-500/15 text-rose-300 border-rose-500/30',
  cancelled: 'bg-slate-700/40 text-slate-400 border-slate-600/40',
}

export function StatusBadge({ value }) {
  const cls = BADGE_STYLES[value] || 'bg-slate-700/40 text-slate-300 border-slate-600/40'
  return (
    <span className={`inline-flex items-center px-2 py-0.5 rounded-md text-xs font-medium border ${cls}`}>
      {value}
    </span>
  )
}

export function PageHeader({ title, subtitle, actions }) {
  return (
    <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 mb-6">
      <div>
        <h1 className="text-xl sm:text-2xl font-semibold tracking-tight text-white">{title}</h1>
        {subtitle && <p className="text-sm text-slate-400 mt-1">{subtitle}</p>}
      </div>
      {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
    </div>
  )
}

export function Modal({ open, onClose, title, children, maxWidth = 'max-w-2xl' }) {
  if (!open) return null
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/70 backdrop-blur-sm">
      <div className={`w-full ${maxWidth} bg-[#0d1117] border border-slate-800 rounded-xl shadow-2xl overflow-hidden max-h-[90vh] flex flex-col`}>
        <div className="flex items-center justify-between px-5 py-4 border-b border-slate-800">
          <h3 className="text-base font-semibold text-white">{title}</h3>
          <button onClick={onClose} className="text-slate-400 hover:text-white p-1 rounded-lg hover:bg-slate-800">
            <X className="w-4 h-4" />
          </button>
        </div>
        <div className="p-5 overflow-y-auto">{children}</div>
      </div>
    </div>
  )
}

export function AlertBanner({ type = 'info', message, onClose }) {
  if (!message) return null
  const styles = {
    error: 'bg-rose-500/10 border-rose-500/30 text-rose-200',
    success: 'bg-emerald-500/10 border-emerald-500/30 text-emerald-200',
    warning: 'bg-amber-500/10 border-amber-500/30 text-amber-200',
    info: 'bg-indigo-500/10 border-indigo-500/30 text-indigo-200',
  }
  return (
    <div className={`mb-4 px-4 py-3 rounded-lg border text-sm flex items-center justify-between gap-3 ${styles[type]}`}>
      <span>{message}</span>
      {onClose && (
        <button onClick={onClose} className="opacity-70 hover:opacity-100">
          <X className="w-4 h-4" />
        </button>
      )}
    </div>
  )
}
