const BASE = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000'

// Django REST Framework reports validation problems as {field: ["message"]};
// our own errors look like {error: "message"}. Turn either into one readable string.
export function extractError(data) {
  if (data && typeof data.error === 'string') return data.error
  if (data && typeof data === 'object') {
    const parts = Object.entries(data).map(([field, msgs]) =>
      `${field}: ${Array.isArray(msgs) ? msgs.join(' ') : msgs}`,
    )
    if (parts.length) return parts.join(' | ')
  }
  return 'Something went wrong. Please try again.'
}

async function post(path, body) {
  let res
  try {
    res = await fetch(`${BASE}${path}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    })
  } catch {
    throw new Error('Cannot reach the server. Is the backend running?')
  }
  const data = await res.json().catch(() => ({}))
  if (!res.ok) throw new Error(extractError(data))
  return data
}

export const analyzeTrip = (payload) => post('/api/analyze/', payload)
