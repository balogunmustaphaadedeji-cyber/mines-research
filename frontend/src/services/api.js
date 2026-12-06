const BASE = ''

let _token = localStorage.getItem('token') || null

async function req(path, opts = {}) {
  const headers = { 'Content-Type': 'application/json', ...(opts.headers || {}) }
  if (_token) headers['Authorization'] = `Bearer ${_token}`
  const res = await fetch(`${BASE}${path}`, { ...opts, headers })
  const text = await res.text()
  let data
  try { data = text ? JSON.parse(text) : null } catch { data = text }
  if (!res.ok) {
    const err = new Error(data?.detail?.message || data?.detail || data?.message || res.statusText)
    err.status = res.status
    err.data = data
    throw err
  }
  return data
}

const api = {
  setToken(t) { _token = t },

  createGuest: () => req('/api/auth/guest', { method: 'POST' }),
  me: () => req('/api/auth/me'),
  adminLogin: (code) => req('/api/auth/admin', { method: 'POST', body: JSON.stringify({ code }) }),
  adminLogout: () => req('/api/auth/admin/logout', { method: 'POST' }),

  health: () => req('/api/health'),
  predictConfig: () => req('/api/predict/config'),
  paymentsConfig: () => req('/api/payments/config'),

  initPayment: (body) => req('/api/payments/initialize', { method: 'POST', body: JSON.stringify(body) }),
  verifyPayment: (reference) => req('/api/payments/verify', { method: 'POST', body: JSON.stringify({ reference }) }),
  paymentHistory: () => req('/api/payments/history'),

  predictRun: (body) => req('/api/predict/run', { method: 'POST', body: JSON.stringify(body) }),
  myRounds: () => req('/api/predict/my-rounds'),
  getRound: (roundId) => req(`/api/predict/rounds/${roundId}`),
  submitReview: (roundId, body) => req(`/api/predict/rounds/${roundId}/review`, { method: 'POST', body: JSON.stringify(body) }),
  publicPerformance: () => req('/api/predict/performance/public'),

  researchAnalyse: (body) => req('/api/research/analyse', { method: 'POST', body: JSON.stringify(body) }),
  researchHistory: () => req('/api/research/history'),
  algorithms: () => req('/api/algorithms'),

  adminSettings: () => req('/api/admin/settings'),
  adminUpdateSettings: (body) => req('/api/admin/settings', { method: 'PUT', body: JSON.stringify(body) }),
  adminPaymentMethods: () => req('/api/admin/payment-methods'),
  adminUpdatePaymentMethod: (code, body) => req(`/api/admin/payment-methods/${code}`, { method: 'PATCH', body: JSON.stringify(body) }),
  adminReviewStats: () => req('/api/admin/reviews/stats'),
  adminReviews: (params = {}) => {
    const q = new URLSearchParams(params).toString()
    return req(`/api/admin/reviews?${q}`)
  },
  adminGetReview: (id) => req(`/api/admin/reviews/${id}`),
  adminUpdateReview: (id, body) => req(`/api/admin/reviews/${id}`, { method: 'PATCH', body: JSON.stringify(body) }),
  adminPerformance: () => req('/api/admin/performance'),
  adminPayments: () => req('/api/admin/payments'),
  adminCleanup: () => req('/api/admin/cleanup-expired', { method: 'POST' }),
  adminUsers: () => req('/api/admin/users'),
  adminAuditLogs: () => req('/api/admin/audit-logs'),
}

export default api
