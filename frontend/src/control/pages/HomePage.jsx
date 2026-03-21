import { useState, useEffect } from 'react'
import { useStatus } from '../../hooks/useStatus'
import { usePetWindow } from '../../context/PetWindowContext'
import StatusBadge from '../components/StatusBadge'
import { API_BASE } from '../../constants'

const cardStyle = { background: '#fff', borderRadius: 12, padding: 20, boxShadow: '0 1px 4px rgba(0,0,0,0.08)' }

export default function HomePage() {
  const { data: status, loading, error } = useStatus()
  const { isPetRunning, launchPet, stopPet, petError } = usePetWindow()
  const [eventsToday, setEventsToday] = useState(null)
  const [pinnedCount, setPinnedCount] = useState(null)

  useEffect(() => {
    fetch(`${API_BASE}/events/today`)
      .then(r => r.json())
      .then(d => setEventsToday(d.total_events ?? 0))
      .catch(() => setEventsToday(0))

    fetch(`${API_BASE}/memory/pinned`)
      .then(r => r.json())
      .then(d => setPinnedCount((d.items ?? d).length))
      .catch(() => setPinnedCount(0))
  }, [])

  if (loading) return <div style={{ color: '#888', padding: 20 }}>Loading status...</div>
  if (error) return <div style={{ color: '#ef4444', padding: 20 }}>Backend error: {error}</div>

  const llm = status?.llm ?? {}
  const lancedb = status?.lancedb ?? {}
  const sqlite = status?.sqlite ?? {}
  const collectors = status?.collectors ?? {}

  return (
    <div>
      <h1 style={{ fontSize: 24, fontWeight: 700, marginBottom: 24, color: '#1a1a2e' }}>Dashboard</h1>

      {/* System Health */}
      <h2 style={{ fontSize: 16, fontWeight: 600, marginBottom: 12, color: '#444' }}>System Health</h2>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 16, marginBottom: 32 }}>
        <div style={cardStyle}>
          <div style={{ fontSize: 12, color: '#888', marginBottom: 8 }}>LLM</div>
          <StatusBadge status={llm.ok ? 'ok' : 'error'} label={llm.ok ? 'Connected' : 'Offline'} />
          {llm.llm_model && <div style={{ fontSize: 12, color: '#666', marginTop: 6 }}>{llm.llm_model}</div>}
          {llm.error && <div style={{ fontSize: 11, color: '#ef4444', marginTop: 4 }}>{llm.error}</div>}
        </div>
        <div style={cardStyle}>
          <div style={{ fontSize: 12, color: '#888', marginBottom: 8 }}>LanceDB</div>
          <StatusBadge status={lancedb.ok ? 'ok' : 'error'} label={lancedb.ok ? 'Ready' : 'Not found'} />
          {lancedb.path && <div style={{ fontSize: 11, color: '#999', marginTop: 6 }}>{lancedb.path}</div>}
        </div>
        <div style={cardStyle}>
          <div style={{ fontSize: 12, color: '#888', marginBottom: 8 }}>SQLite</div>
          <StatusBadge status={sqlite.ok ? 'ok' : 'error'} label={sqlite.ok ? 'Ready' : 'Not found'} />
          {sqlite.path && <div style={{ fontSize: 11, color: '#999', marginTop: 6 }}>{sqlite.path}</div>}
        </div>
        <div style={cardStyle}>
          <div style={{ fontSize: 12, color: '#888', marginBottom: 8 }}>Collectors</div>
          <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
            <StatusBadge status={collectors.file_watcher} label={`File watcher: ${collectors.file_watcher ?? 'unknown'}`} />
            <StatusBadge status={collectors.window_tracker} label={`Window tracker: ${collectors.window_tracker ?? 'unknown'}`} />
            <StatusBadge status={collectors.screenpipe} label={`Screenpipe: ${collectors.screenpipe ?? 'unknown'}`} />
          </div>
        </div>
      </div>

      {/* Quick Stats */}
      <h2 style={{ fontSize: 16, fontWeight: 600, marginBottom: 12, color: '#444' }}>Quick Stats</h2>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 16, marginBottom: 32 }}>
        <div style={cardStyle}>
          <div style={{ fontSize: 12, color: '#888', marginBottom: 4 }}>Events Today</div>
          <div style={{ fontSize: 28, fontWeight: 700, color: '#1a1a2e' }}>{eventsToday ?? '—'}</div>
        </div>
        <div style={cardStyle}>
          <div style={{ fontSize: 12, color: '#888', marginBottom: 4 }}>Total Events</div>
          <div style={{ fontSize: 28, fontWeight: 700, color: '#1a1a2e' }}>{status?.events_total ?? '—'}</div>
        </div>
        <div style={cardStyle}>
          <div style={{ fontSize: 12, color: '#888', marginBottom: 4 }}>Pinned Memories</div>
          <div style={{ fontSize: 28, fontWeight: 700, color: '#1a1a2e' }}>{pinnedCount ?? '—'}</div>
        </div>
      </div>

      {/* Pet Control */}
      <h2 style={{ fontSize: 16, fontWeight: 600, marginBottom: 12, color: '#444' }}>Desktop Pet</h2>
      <div style={{ ...cardStyle, maxWidth: 400, textAlign: 'center' }}>
        <div style={{ fontSize: 14, color: '#555', marginBottom: 16 }}>
          Pet is <strong>{isPetRunning ? 'running' : 'not running'}</strong>
        </div>
        {petError && <div style={{ fontSize: 12, color: '#ef4444', marginBottom: 12 }}>{petError}</div>}
        {!isPetRunning ? (
          <button
            onClick={launchPet}
            style={{ background: '#22c55e', color: '#fff', border: 'none', borderRadius: 8, padding: '10px 28px', fontSize: 14, cursor: 'pointer', fontWeight: 600 }}
          >
            Launch Pet
          </button>
        ) : (
          <button
            onClick={stopPet}
            style={{ background: '#94a3b8', color: '#fff', border: 'none', borderRadius: 8, padding: '10px 28px', fontSize: 14, cursor: 'pointer', fontWeight: 600 }}
          >
            Stop Pet
          </button>
        )}
      </div>
    </div>
  )
}
