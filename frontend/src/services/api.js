const API = import.meta.env.VITE_API_URL || ''

function headers() {
  const h = { 'Content-Type': 'application/json' }
  const token = localStorage.getItem('token')
  if (token) h['Authorization'] = `Bearer ${token}`
  return h
}

async function req(path, opts = {}) {
  const res = await fetch(`${API}${path}`, {
    ...opts,
    headers: { ...headers(), ...(opts.headers || {}) },
  })
  const data = await res.json().catch(() => ({}))
  if (!res.ok) {
    const msg = data.detail || data.message || res.statusText || 'Request failed'
    throw new Error(typeof msg === 'string' ? msg : JSON.stringify(msg))
  }
  return data
}

export const api = {
  // Auth
  register: (body) => req('/api/auth/register', { method: 'POST', body: JSON.stringify(body) }),
  login: (body) => req('/api/auth/login', { method: 'POST', body: JSON.stringify(body) }),
  me: () => req('/api/auth/me'),

  // Health / config
  health: () => req('/api/health'),
  predictConfig: () => req('/api/predict/config'),
  paymentsConfig: () => req('/api/payments/config'),

  // Payments
  initPayment: (body) => req('/api/payments/initialize', { method: 'POST', body: JSON.stringify(body) }),
  verifyPayment: (reference) => req('/api/payments/verify', { method: 'POST', body: JSON.stringify({ reference }) }),
  bankSubmit: (body) => req('/api/payments/bank-submit', { method: 'POST', body: JSON.stringify(body) }),
  paymentHistory: () => req('/api/payments/history'),

  // Predict
  predictRun: (body) => req('/api/predict/run', { method: 'POST', body: JSON.stringify(body) }),
  myRounds: () => req('/api/predict/my-rounds'),
  getRound: (roundId) => req(`/api/predict/rounds/${roundId}`),
  submitReview: (roundId, body) => req(`/api/predict/rounds/${roundId}/review`, { method: 'POST', body: JSON.stringify(body) }),
  publicPerformance: () => req('/api/predict/performance/public'),

  // Research (kept)
  researchAnalyse: (body) => req('/api/research/analyse', { method: 'POST', body: JSON.stringify(body) }),
  researchHistory: () => req('/api/research/history'),
  algorithms: () => req('/api/algorithms'),

  // Admin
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
  adminPendingPayments: () => req('/api/admin/payments/pending'),
  adminConfirmPayment: (id) => req(`/api/admin/payments/${id}/confirm`, { method: 'POST' }),
  adminRejectPayment: (id) => req(`/api/admin/payments/${id}/reject`, { method: 'POST' }),
  adminCleanup: () => req('/api/admin/cleanup-expired', { method: 'POST' }),
  adminUsers: () => req('/api/admin/users'),
  adminAuditLogs: () => req('/api/admin/audit-logs'),
}

export default api
