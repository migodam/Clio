import { useState, useEffect, useCallback } from 'react'
import { invoke } from '@tauri-apps/api/core'
import { useStatus } from '../../hooks/useStatus'
import { usePetWindow } from '../../context/PetWindowContext'
import StatusBadge from '../components/StatusBadge'
import { API_BASE } from '../../constants'
import { pushDebugLog } from '../../debugLog'
import { fetchJson } from '../backendFetch'

const cardStyle = {
  background: '#fff',
  borderRadius: 12,
  padding: 20,
  boxShadow: '0 1px 4px rgba(0,0,0,0.08)',
}

function llmLabel(status) {
  if (!status) return 'Checking'
  if (status.ok) return 'Connected'
  return 'Unavailable'
}

export default function HomePage() {
  const { data: status, loading, error, refetch } = useStatus()
  const { isPetRunning, launchPet, stopPet, petError, refreshPetState } = usePetWindow()
  const [eventsToday, setEventsToday] = useState(null)
  const [pinnedCount, setPinnedCount] = useState(null)
  const [backendRunning, setBackendRunning] = useState(false)
  const [backendError, setBackendError] = useState(null)
  const [backendLoading, setBackendLoading] = useState(false)

  const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms))

  useEffect(() => {
    fetchJson(`${API_BASE}/events/today`, 'Events request failed', { timeoutMs: 2500 })
      .then((data) => setEventsToday(data.total_events ?? 0))
      .catch(() => setEventsToday(0))

    fetchJson(`${API_BASE}/memory/pinned`, 'Memory request failed', { timeoutMs: 2500 })
      .then((data) => setPinnedCount((data.items ?? []).length))
      .catch(() => setPinnedCount(0))
  }, [])

  const checkBackend = useCallback(async () => {
    try {
      const running = await invoke('get_backend_running')
      setBackendRunning(running)
    } catch {
      setBackendRunning(false)
    }
  }, [])

  useEffect(() => {
    checkBackend()
    const id = setInterval(checkBackend, 3000)
    return () => clearInterval(id)
  }, [checkBackend])

  useEffect(() => {
    refreshPetState()
  }, [refreshPetState])

  const waitForBackendState = useCallback(async (shouldBeRunning) => {
    for (let attempt = 0; attempt < 8; attempt += 1) {
      let reachable = false
      try {
        await fetchJson(`${API_BASE}/status`, 'Status request failed', { timeoutMs: 1200 })
        reachable = true
      } catch {
        reachable = false
      }

      await checkBackend()

      if ((shouldBeRunning && reachable) || (!shouldBeRunning && !reachable)) {
        await refetch()
        return true
      }

      await sleep(350)
    }

    await refetch()
    return false
  }, [checkBackend, refetch])

  const handleStartBackend = async () => {
    setBackendLoading(true)
    setBackendError(null)
    try {
      pushDebugLog({ source: 'home', message: 'invoke start_backend' })
      await invoke('start_backend')
      const started = await waitForBackendState(true)
      if (!started) {
        setBackendError('Backend process was started, but /status did not become reachable in time.')
        pushDebugLog({ level: 'warn', source: 'home', message: 'Backend start invoked but /status did not become reachable in time.' })
      }
    } catch (e) {
      setBackendError(String(e))
      pushDebugLog({ level: 'error', source: 'home', message: `start_backend failed: ${String(e)}` })
    } finally {
      setBackendLoading(false)
    }
  }

  const handleStopBackend = async () => {
    setBackendLoading(true)
    setBackendError(null)
    try {
      pushDebugLog({ source: 'home', message: 'invoke stop_backend' })
      await invoke('stop_backend')
      setBackendRunning(false)
      const stopped = await waitForBackendState(false)
      if (!stopped) {
        setBackendError('Clio backend is still reachable. If you started another backend process manually, stop that process first.')
        pushDebugLog({ level: 'warn', source: 'home', message: 'Backend still reachable after stop_backend.' })
      }
    } catch (e) {
      setBackendError(String(e))
      pushDebugLog({ level: 'error', source: 'home', message: `stop_backend failed: ${String(e)}` })
    } finally {
      setBackendLoading(false)
    }
  }

  const llm = status?.llm ?? {}
  const lancedb = status?.lancedb ?? {}
  const sqlite = status?.sqlite ?? {}
  const persistence = status?.persistence ?? {}
  const collectors = status?.collectors ?? {}
  const capabilities = status?.capabilities ?? {}
  const backendPort = status?.backend_port ?? 8765
  const backendAvailable = backendRunning || (Boolean(status) && !error)

  return (
    <div>
      <h1 style={{ fontSize: 24, fontWeight: 700, marginBottom: 24, color: '#1a1a2e' }}>Dashboard</h1>

      {loading && <div style={{ color: '#888', marginBottom: 16 }}>Loading status...</div>}
      {error && <div style={{ color: '#ef4444', marginBottom: 16 }}>Backend status unavailable: {error}</div>}

      <h2 style={{ fontSize: 16, fontWeight: 600, marginBottom: 12, color: '#444' }}>System Health</h2>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 16, marginBottom: 32 }}>
        <div style={cardStyle}>
          <div style={{ fontSize: 12, color: '#888', marginBottom: 8 }}>LLM</div>
          <StatusBadge status={llm.ok ? 'ok' : 'error'} label={llmLabel(llm)} />
          <div style={{ fontSize: 12, color: '#666', marginTop: 6 }}>{llm.llm_model || llm.model || 'Not configured'}</div>
          {!llm.ok && llm.error && <div style={{ fontSize: 11, color: '#ef4444', marginTop: 4 }}>{llm.error}</div>}
        </div>

        <div style={cardStyle}>
          <div style={{ fontSize: 12, color: '#888', marginBottom: 8 }}>Storage</div>
          <StatusBadge status={lancedb.ok && sqlite.ok ? 'ok' : 'error'} label={lancedb.ok && sqlite.ok ? 'Ready' : 'Needs attention'} />
          <div style={{ fontSize: 11, color: '#999', marginTop: 6 }}>LanceDB: {lancedb.path || '--'}</div>
          <div style={{ fontSize: 11, color: '#999', marginTop: 4 }}>SQLite: {sqlite.path || '--'}</div>
          <div style={{ fontSize: 11, color: '#666', marginTop: 8 }}>
            SQLite events/files: {persistence.sqlite?.events ?? '--'} / {persistence.sqlite?.files ?? '--'}
          </div>
          <div style={{ fontSize: 11, color: '#666', marginTop: 4 }}>
            Lance events/files: {persistence.lancedb?.lance_events ?? '--'} / {persistence.lancedb?.lance_files ?? '--'}
          </div>
        </div>

        <div style={cardStyle}>
          <div style={{ fontSize: 12, color: '#888', marginBottom: 8 }}>Capabilities</div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
            <StatusBadge status={capabilities.ollama_available ? 'ok' : 'unavailable'} label={`Ollama: ${capabilities.ollama_available ? 'ready' : 'not ready'}`} />
            <StatusBadge status={capabilities.embed_model_ready ? 'ok' : 'unavailable'} label={`Embeddings: ${capabilities.embed_model_ready ? 'ready' : 'not ready'}`} />
            <StatusBadge status={capabilities.screenpipe_available ? 'ok' : 'disabled'} label={`ScreenPipe: ${capabilities.screenpipe_available ? 'available' : 'optional / unavailable'}`} />
          </div>
        </div>

        <div style={cardStyle}>
          <div style={{ fontSize: 12, color: '#888', marginBottom: 8 }}>Collectors</div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
            <StatusBadge status={collectors.file_watcher} label={`File watcher: ${collectors.file_watcher ?? 'unknown'}`} />
            <StatusBadge status={collectors.window_tracker} label={`Window tracker: ${collectors.window_tracker ?? 'unknown'}`} />
            <StatusBadge status={collectors.screenpipe} label={`ScreenPipe: ${collectors.screenpipe ?? 'unknown'}`} />
          </div>
        </div>
      </div>

      <h2 style={{ fontSize: 16, fontWeight: 600, marginBottom: 12, color: '#444' }}>Quick Stats</h2>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 16, marginBottom: 32 }}>
        <div style={cardStyle}>
          <div style={{ fontSize: 12, color: '#888', marginBottom: 4 }}>Events Today</div>
          <div style={{ fontSize: 28, fontWeight: 700, color: '#1a1a2e' }}>{eventsToday ?? '--'}</div>
        </div>
        <div style={cardStyle}>
          <div style={{ fontSize: 12, color: '#888', marginBottom: 4 }}>Total Events</div>
          <div style={{ fontSize: 28, fontWeight: 700, color: '#1a1a2e' }}>{status?.events_total ?? '--'}</div>
        </div>
        <div style={cardStyle}>
          <div style={{ fontSize: 12, color: '#888', marginBottom: 4 }}>Pinned Memories</div>
          <div style={{ fontSize: 28, fontWeight: 700, color: '#1a1a2e' }}>{pinnedCount ?? '--'}</div>
        </div>
      </div>

      <h2 style={{ fontSize: 16, fontWeight: 600, marginBottom: 12, color: '#444' }}>Process Control</h2>
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 16 }}>
        <div style={{ ...cardStyle, textAlign: 'center' }}>
          <div style={{ fontSize: 13, fontWeight: 600, color: '#333', marginBottom: 12 }}>Backend Server</div>
          <div style={{ marginBottom: 12 }}>
            <StatusBadge
              status={backendAvailable ? 'ok' : 'stopped'}
              label={backendAvailable ? `Running on port ${backendPort}` : 'Stopped'}
            />
          </div>
          {backendError && <div style={{ fontSize: 12, color: '#ef4444', marginBottom: 10 }}>{backendError}</div>}
          {!backendAvailable ? (
            <button
              onClick={handleStartBackend}
              disabled={backendLoading}
              style={{ background: '#3b82f6', color: '#fff', border: 'none', borderRadius: 8, padding: '9px 24px', fontSize: 13, cursor: backendLoading ? 'not-allowed' : 'pointer', fontWeight: 600, opacity: backendLoading ? 0.7 : 1 }}
            >
              {backendLoading ? 'Starting...' : 'Start Backend'}
            </button>
          ) : (
            <button
              onClick={handleStopBackend}
              disabled={backendLoading}
              style={{ background: '#ef4444', color: '#fff', border: 'none', borderRadius: 8, padding: '9px 24px', fontSize: 13, cursor: backendLoading ? 'not-allowed' : 'pointer', fontWeight: 600, opacity: backendLoading ? 0.7 : 1 }}
            >
              {backendLoading ? 'Stopping...' : 'Stop Backend'}
            </button>
          )}
        </div>

        <div style={{ ...cardStyle, textAlign: 'center' }}>
          <div style={{ fontSize: 13, fontWeight: 600, color: '#333', marginBottom: 12 }}>Desktop Pet</div>
          <div style={{ marginBottom: 12 }}>
            <StatusBadge status={isPetRunning ? 'ok' : 'stopped'} label={isPetRunning ? 'Running' : 'Not running'} />
          </div>
          {petError && <div style={{ fontSize: 12, color: '#ef4444', marginBottom: 10 }}>{petError}</div>}
          {!isPetRunning ? (
            <button
              onClick={launchPet}
              style={{ background: '#22c55e', color: '#fff', border: 'none', borderRadius: 8, padding: '9px 24px', fontSize: 13, cursor: 'pointer', fontWeight: 600 }}
            >
              Launch Pet
            </button>
          ) : (
            <button
              onClick={stopPet}
              style={{ background: '#94a3b8', color: '#fff', border: 'none', borderRadius: 8, padding: '9px 24px', fontSize: 13, cursor: 'pointer', fontWeight: 600 }}
            >
              Stop Pet
            </button>
          )}
        </div>
      </div>
    </div>
  )
}
