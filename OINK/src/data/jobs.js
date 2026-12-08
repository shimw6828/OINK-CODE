const apiBase = (import.meta.env.VITE_API_BASE_URL || '/api').replace(/\/$/, '')

async function readJson(response) {
  const body = await response.json().catch(() => null)
  if (!response.ok) throw new Error(body?.detail || `HTTP ${response.status}`)
  return body
}

export async function submitJob(fasta) {
  return readJson(await fetch(`${apiBase}/jobs`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ fasta }),
  }))
}

export async function submitTrackJob(file, samples) {
  const body = new FormData()
  body.append('file', file)
  for (const sample of samples) body.append('samples', sample)
  return readJson(await fetch(`${apiBase}/jobs/track`, { method: 'POST', body }))
}

export async function submitHiCJob(file, tissues) {
  const body = new FormData()
  body.append('file', file)
  for (const tissue of tissues) body.append('tissues', tissue)
  return readJson(await fetch(`${apiBase}/jobs/3d`, { method: 'POST', body }))
}

export async function getHiCMatrix(dataUrl) {
  const response = await fetch(`${apiBase.replace(/\/api$/, '')}${dataUrl}`)
  if (!response.ok) throw new Error(`HTTP ${response.status}`)
  return response.arrayBuffer()
}

export async function getJob(jobId) {
  return readJson(await fetch(`${apiBase}/jobs/${encodeURIComponent(jobId)}`))
}

export async function getJobResult(jobId) {
  return readJson(await fetch(`${apiBase}/jobs/${encodeURIComponent(jobId)}/result`))
}

export function jobDownloadUrl(jobId) {
  return `${apiBase}/jobs/${encodeURIComponent(jobId)}/download`
}
