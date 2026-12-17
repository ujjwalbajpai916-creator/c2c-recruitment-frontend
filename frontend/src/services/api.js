import axios from 'axios'

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '',
})

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('c2c_token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

export const candidatesApi = {
  list: () => api.get('/api/candidates').then((r) => r.data),
  create: (data) => api.post('/api/candidates', data).then((r) => r.data),
  update: (id, data) => api.put(`/api/candidates/${id}`, data).then((r) => r.data),
  remove: (id) => api.delete(`/api/candidates/${id}`).then((r) => r.data),
  uploadResume: (id, file) => {
    const fd = new FormData()
    fd.append('file', file)
    return api.post(`/api/candidates/${id}/upload-resume`, fd).then((r) => r.data)
  },
  resumes: (id) => api.get(`/api/candidates/${id}/resumes`).then((r) => r.data),
}

export const recruitersApi = {
  list: (params) => api.get('/api/recruiters', { params }).then((r) => r.data),
  create: (data) => api.post('/api/recruiters', data).then((r) => r.data),
  update: (id, data) => api.put(`/api/recruiters/${id}`, data).then((r) => r.data),
  remove: (id) => api.delete(`/api/recruiters/${id}`).then((r) => r.data),
  previewCsv: (file) => {
    const fd = new FormData()
    fd.append('file', file)
    return api.post('/api/recruiters/import/preview', fd).then((r) => r.data)
  },
  commitCsv: (payload) => api.post('/api/recruiters/import/commit', payload).then((r) => r.data),
  exportCsvUrl: '/api/recruiters/export/csv',
}

export const jobsApi = {
  list: (params) => api.get('/api/jobs', { params }).then((r) => r.data),
  create: (data) => api.post('/api/jobs', data).then((r) => r.data),
  update: (id, data) => api.put(`/api/jobs/${id}`, data).then((r) => r.data),
  reevaluate: (id) => api.post(`/api/jobs/${id}/reevaluate`).then((r) => r.data),
  extractUrl: (url) => api.post('/api/jobs/extract-url', { url }).then((r) => r.data),
  remove: (id) => api.delete(`/api/jobs/${id}`).then((r) => r.data),
}

export const resumesApi = {
  list: (params) => api.get('/api/resumes', { params }).then((r) => r.data),
  get: (id) => api.get(`/api/resumes/${id}`).then((r) => r.data),
  customize: (data) => api.post('/api/resumes/customize', data).then((r) => r.data),
  approve: (id, approved) => api.post(`/api/resumes/${id}/approve`, { approved }).then((r) => r.data),
  docxUrl: (id) => `/api/resumes/${id}/download/docx`,
  pdfUrl: (id, inline = false) => `/api/resumes/${id}/download/pdf?inline=${inline}`,
}

export const outreachApi = {
  list: (params) => api.get('/api/outreach', { params }).then((r) => r.data),
  generate: (data) => api.post('/api/outreach/generate', data).then((r) => r.data),
  update: (id, data) => api.put(`/api/outreach/${id}`, data).then((r) => r.data),
  approve: (id, approved, reason = null) =>
    api.post(`/api/outreach/${id}/approve`, { approved, reason }).then((r) => r.data),
  send: (id) => api.post(`/api/outreach/${id}/send`).then((r) => r.data),
  remove: (id) => api.delete(`/api/outreach/${id}`).then((r) => r.data),
}

export const followupsApi = {
  list: (params) => api.get('/api/followups', { params }).then((r) => r.data),
  eligible: () => api.get('/api/followups/eligible').then((r) => r.data),
  generate: (data) => api.post('/api/followups/generate', data).then((r) => r.data),
  update: (id, data) => api.put(`/api/followups/${id}`, data).then((r) => r.data),
  approve: (id) => api.post(`/api/followups/${id}/approve`).then((r) => r.data),
  cancel: (id) => api.post(`/api/followups/${id}/cancel`).then((r) => r.data),
  send: (id) => api.post(`/api/followups/${id}/send`).then((r) => r.data),
}

export const repliesApi = {
  list: () => api.get('/api/replies').then((r) => r.data),
  markRead: (id) => api.post(`/api/replies/${id}/mark-read`).then((r) => r.data),
  sync: () => api.post('/api/replies/sync').then((r) => r.data),
  simulate: (data) => api.post('/api/replies/simulate-inbound', data).then((r) => r.data),
}

export const analyticsApi = {
  overview: (params) => api.get('/api/analytics/overview', { params }).then((r) => r.data),
  csvReportUrl: (params = {}) => {
    const qs = new URLSearchParams(params).toString()
    return `/api/analytics/report/csv${qs ? `?${qs}` : ''}`
  },
  htmlReportUrl: (params = {}) => {
    const qs = new URLSearchParams(params).toString()
    return `/api/analytics/report/html${qs ? `?${qs}` : ''}`
  },
}

export const settingsApi = {
  getAi: () => api.get('/api/settings/ai').then((r) => r.data),
  updateAi: (data) => api.put('/api/settings/ai', data).then((r) => r.data),
  testAi: (provider, model) => api.post('/api/settings/ai/test', { provider, model }).then((r) => r.data),
  aiUsage: () => api.get('/api/settings/ai/usage').then((r) => r.data),
  getApp: () => api.get('/api/settings/app').then((r) => r.data),
  updateApp: (data) => api.put('/api/settings/app', data).then((r) => r.data),
  gmailOAuthStatus: () => api.get('/api/settings/gmail-oauth-status').then((r) => r.data),
  listFilterRules: () => api.get('/api/settings/filter-rules').then((r) => r.data),
  createFilterRule: (data) => api.post('/api/settings/filter-rules', data).then((r) => r.data),
  toggleFilterRule: (id) => api.patch(`/api/settings/filter-rules/${id}/toggle`).then((r) => r.data),
  deleteFilterRule: (id) => api.delete(`/api/settings/filter-rules/${id}`).then((r) => r.data),
  backup: () => api.post('/api/settings/backup').then((r) => r.data),
  auditLogs: () => api.get('/api/settings/audit-logs').then((r) => r.data),
  seedDemo: () => api.post('/api/settings/demo/seed').then((r) => r.data),
  clearDemo: () => api.delete('/api/settings/demo/clear').then((r) => r.data),
}

export const authApi = {
  me: () => api.get('/api/auth/me').then((r) => r.data),
  login: (email, password) => api.post('/api/auth/login', { email, password }).then((r) => r.data),
}

export default api
