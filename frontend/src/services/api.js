import { getToken } from './auth'

const API = (import.meta.env.VITE_API_URL || 'http://localhost:8000').replace(/\/$/, '')

export async function api(method, path, body, query) {
  const token = await getToken()
  const qs = query ? '?' + new URLSearchParams(query).toString() : ''
  const res = await fetch(API + path + qs, {
    method,
    headers: { 'Content-Type': 'application/json', ...(token ? { Authorization: `Bearer ${token}` } : {}) },
    body: body === undefined ? undefined : JSON.stringify(body),
  })
  const type = res.headers.get('Content-Type') || ''
  const data = type.includes('json') ? await res.json().catch(() => ({})) : await res.text()
  if (!res.ok) {
    const err = new Error(data?.error || 'Something went wrong. Please try again.')
    err.status = res.status
    throw err
  }
  return data
}
api.get = (p, q) => api('GET', p, undefined, q)
api.post = (p, b = {}) => api('POST', p, b)
api.put = (p, b = {}) => api('PUT', p, b)
api.del = (p) => api('DELETE', p)

// Upload a payment screenshot using a short-lived pre-signed URL (S3) and return its key.
export async function uploadProof(gid, file) {
  if (!['image/png', 'image/jpeg', 'image/webp'].includes(file.type)) throw new Error('Use a PNG, JPG or WebP image')
  if (file.size > 5 * 1024 * 1024) throw new Error('Screenshot must be under 5 MB')
  const { key, upload_url } = await api.post(`/groups/${gid}/payments/upload-url`, { content_type: file.type })
  const r = await fetch(upload_url, { method: 'PUT', headers: { 'Content-Type': file.type }, body: file })
  if (!r.ok) throw new Error('Upload failed. Please try again.')
  return key
}

export function downloadCsv(gid, kind) {
  return api.get(`/groups/${gid}/export/${kind}`).then((text) => {
    const url = URL.createObjectURL(new Blob([text], { type: 'text/csv' }))
    const a = Object.assign(document.createElement('a'), { href: url, download: `winterfest-${kind}.csv` })
    a.click()
    URL.revokeObjectURL(url)
  })
}
