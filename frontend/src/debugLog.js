const STORAGE_KEY = 'clio_debug_logs_v2'
const EVENT_NAME = 'clio-debug-store'
const MAX_LOGS = 300

function tsValue(ts) {
  if (typeof ts === 'number') return ts
  const parsed = Date.parse(String(ts || ''))
  return Number.isNaN(parsed) ? 0 : parsed
}

function safeParse(value) {
  if (!value) return []
  try {
    const parsed = JSON.parse(value)
    return Array.isArray(parsed) ? parsed : []
  } catch {
    return []
  }
}

function readLogs() {
  if (typeof window === 'undefined') return []
  return safeParse(window.localStorage.getItem(STORAGE_KEY))
}

function writeLogs(logs) {
  if (typeof window === 'undefined') return
  window.localStorage.setItem(STORAGE_KEY, JSON.stringify(logs.slice(0, MAX_LOGS)))
  window.dispatchEvent(new CustomEvent(EVENT_NAME, { detail: logs.slice(0, MAX_LOGS) }))
}

export function getDebugLogs() {
  return readLogs()
}

export function pushDebugLog(entry) {
  if (typeof window === 'undefined') return

  const logs = readLogs()
  const normalized = {
    id: `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
    ts: new Date().toISOString(),
    level: entry.level || 'info',
    source: entry.source || window.location.hash || window.location.pathname || 'frontend',
    message: String(entry.message || ''),
  }

  writeLogs([normalized, ...logs])
}

export function mergeDebugLogs(entries) {
  if (typeof window === 'undefined' || !Array.isArray(entries)) return

  const current = readLogs()
  const merged = [...entries, ...current]
  const seen = new Set()
  const deduped = []

  for (const log of merged) {
    const key = log.id || `${log.ts}-${log.source}-${log.message}`
    if (seen.has(key)) continue
    seen.add(key)
    deduped.push(log)
  }

  deduped.sort((a, b) => tsValue(b.ts) - tsValue(a.ts))
  writeLogs(deduped)
}

export function clearDebugLogs() {
  writeLogs([])
}

export function subscribeDebugLogs(callback) {
  if (typeof window === 'undefined') return () => {}

  const handleLocal = (event) => callback(event.detail || readLogs())
  const handleStorage = (event) => {
    if (event.key === STORAGE_KEY) callback(readLogs())
  }

  callback(readLogs())
  window.addEventListener(EVENT_NAME, handleLocal)
  window.addEventListener('storage', handleStorage)

  return () => {
    window.removeEventListener(EVENT_NAME, handleLocal)
    window.removeEventListener('storage', handleStorage)
  }
}
