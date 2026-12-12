export async function auth(path, body) {
  const response = await fetch('/auth/' + path, body && {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
  const data = await response.json().catch(() => ({}))
  if (!response.ok) throw new Error(data.detail || 'Service unavailable. Please retry.')
  return data
}
