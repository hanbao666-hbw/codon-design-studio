const BASE = '/api'

async function request(path, options = {}) {
  const response = await fetch(BASE + path, options)
  const data = await response.json().catch(() => ({}))
  if (!response.ok) {
    const error = new Error(data.error || `请求失败 (${response.status})`)
    error.kind = data.kind
    error.status = response.status
    throw error
  }
  return data
}

const json = (payload) => ({
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify(payload)
})

export const getHosts = () => request('/hosts')
export const postDesign = (payload) => request('/design', json(payload))
export const postValidate = (payload) => request('/validate', json(payload))
export const getHistory = (limit = 20) => request(`/history?limit=${limit}`)
export const getHistoryItem = (id) => request(`/history/${id}`)
