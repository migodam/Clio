function buildFetchError(error) {
  if (error?.name === 'AbortError') {
    return new Error('Request timed out while waiting for the Clio backend.')
  }
  if (error instanceof TypeError && /Failed to fetch/i.test(error.message || '')) {
    return new Error(
      'Could not reach the Clio backend. If a backend error window is open, fix that first and restart Clio.',
    )
  }
  return error
}

async function readPayload(response) {
  if (typeof response.json === 'function') {
    try {
      return await response.json()
    } catch {
      // fall through
    }
  }

  if (typeof response.text === 'function') {
    const text = await response.text()
    if (!text) return null
    try {
      return JSON.parse(text)
    } catch {
      return text
    }
  }

  return null
}

export async function requestJson(url, init = {}, errorPrefix = 'Request failed', options = {}) {
  const timeoutMs = options.timeoutMs ?? 3000
  const controller = new AbortController()
  const timeoutId = window.setTimeout(() => controller.abort(), timeoutMs)
  let response
  try {
    response = await fetch(url, { ...init, signal: init.signal || controller.signal })
  } catch (error) {
    window.clearTimeout(timeoutId)
    throw buildFetchError(error)
  }
  window.clearTimeout(timeoutId)

  const payload = await readPayload(response)
  if (!response.ok) {
    const detail =
      payload && typeof payload === 'object'
        ? payload.error || payload.detail
        : payload
    throw new Error(detail ? `${errorPrefix}: ${detail}` : `${errorPrefix}: HTTP ${response.status}`)
  }

  return payload
}

export async function fetchJson(url, errorPrefix = 'Request failed', options = {}) {
  return requestJson(url, {}, errorPrefix, options)
}
