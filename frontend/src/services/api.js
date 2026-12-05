// Relative /api – works for both local proxy and single Render service
const BASE = ''

async function request(path, options = {}) {
  const res = await fetch(`${BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...(options.headers || {}) },
    ...options,
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }))
    throw new Error(typeof err.detail === 'string' ? err.detail : JSON.stringify(err.detail || err))
  }
  return res.json()
}

export const api = {
  health: () => request('/api/health'),
  algorithms: () => request('/api/algorithms'),
  calculate: (body) => request('/api/calculate', { method: 'POST', body: JSON.stringify(body) }),
  research: (body) => request('/api/research', { method: 'POST', body: JSON.stringify(body) }),
  listRounds: (params = {}) => {
    const q = new URLSearchParams(params).toString()
    return request(`/api/rounds${q ? '?' + q : ''}`)
  },
  getRound: (id) => request(`/api/rounds/${id}`),
  deleteRound: (id) => request(`/api/rounds/${id}`, { method: 'DELETE' }),
  statistics: () => request('/api/statistics'),
  exportCsvUrl: () => '/api/rounds/export/csv',
}
