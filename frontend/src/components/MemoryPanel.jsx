import { useState, useEffect, useRef, useCallback } from 'react'
import { API_BASE } from '../constants'

function fmt(isoOrDate) {
  if (!isoOrDate) return '—'
  const d = new Date(isoOrDate.includes('T') ? isoOrDate : isoOrDate * 1000)
  return d.toLocaleDateString()
}

function fmtTime(ts) {
  const d = new Date(ts * 1000)
  return d.toTimeString().slice(0, 5)  // HH:MM
}

function collectorDot(status) {
  if (status === 'running') return '🟢'
  if (status === 'stopped') return '🔴'
  return '⚪'
}

export default function MemoryPanel({ show, onClose }) {
  const [pinned, setPinned] = useState([])
  const [todayData, setTodayData] = useState(null)
  const [statusData, setStatusData] = useState(null)
  const [fadingIds, setFadingIds] = useState(new Set())
  const [isLoading, setIsLoading] = useState(false)
  const [fetchError, setFetchError] = useState(false)
  const panelRef = useRef(null)
  const deleteTimerRef = useRef(null)

  const fetchAll = useCallback(async () => {
    setIsLoading(true)
    setFetchError(false)
    try {
      const [p, t, s] = await Promise.all([
        fetch(`${API_BASE}/memory/pinned`).then(r => r.json()),
        fetch(`${API_BASE}/events/today`).then(r => r.json()),
        fetch(`${API_BASE}/status`).then(r => r.json()),
      ])
      setPinned(p)
      setTodayData(t)
      setStatusData(s)
    } catch {
      setFetchError(true)
    } finally {
      setIsLoading(false)
    }
  }, [])

  useEffect(() => {
    if (!show) return
    fetchAll()
  }, [show, fetchAll])

  async function deleteMemory(id) {
    setFadingIds(prev => new Set([...prev, id]))
    try {
      const resp = await fetch(`${API_BASE}/memory/${id}`, { method: 'DELETE' })
      if (resp.ok) {
        deleteTimerRef.current = setTimeout(() => {
          setPinned(prev => prev.filter(m => m.id !== id))
          setFadingIds(prev => { const s = new Set(prev); s.delete(id); return s })
        }, 300)
      } else {
        // Restore opacity on failure
        setFadingIds(prev => { const s = new Set(prev); s.delete(id); return s })
      }
    } catch {
      setFadingIds(prev => { const s = new Set(prev); s.delete(id); return s })
    }
  }

  useEffect(() => {
    return () => { if (deleteTimerRef.current) clearTimeout(deleteTimerRef.current) }
  }, [])

  // Close on click-outside
  useEffect(() => {
    if (!show) return
    const handler = (e) => {
      if (panelRef.current && !panelRef.current.contains(e.target)) onClose()
    }
    document.addEventListener('mousedown', handler)
    return () => document.removeEventListener('mousedown', handler)
  }, [show, onClose])

  // Close on Escape
  useEffect(() => {
    if (!show) return
    const handler = (e) => { if (e.key === 'Escape') onClose() }
    document.addEventListener('keydown', handler)
    return () => document.removeEventListener('keydown', handler)
  }, [show, onClose])

  if (!show) return null

  const panelStyle = {
    position: 'fixed',
    right: 8, top: 8,
    width: 280,
    maxHeight: '90vh',
    overflowY: 'auto',
    background: 'rgba(255,255,255,0.97)',
    borderRadius: 8,
    padding: 10,
    fontSize: 11,
    zIndex: 50,
    boxSizing: 'border-box',
    boxShadow: '0 2px 12px rgba(0,0,0,0.15)',
  }

  // Today's activity bars
  const topApps = todayData?.top_apps?.slice(0, 3) || []
  const maxCount = topApps[0]?.count || 1

  // Last 5 events
  const recentEvents = todayData?.events?.slice(-5).reverse() || []

  return (
    <div ref={panelRef} style={panelStyle}>
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8 }}>
        <strong>🧠 Memory</strong>
        <button onClick={onClose} style={{ background: 'none', border: 'none', cursor: 'pointer', fontSize: 14 }}>×</button>
      </div>

      {/* Section 1: Pinned */}
      <div style={{ marginBottom: 10 }}>
        <div style={{ fontWeight: 'bold', marginBottom: 4, color: '#555' }}>📌 Pinned</div>
        {pinned.length === 0 ? (
          <div style={{ color: '#aaa', fontSize: 10 }}>Drop files on me to pin them!</div>
        ) : (
          pinned.map(mem => (
            <div
              key={mem.id}
              style={{
                display: 'flex', alignItems: 'center', justifyContent: 'space-between',
                marginBottom: 3, padding: '2px 0',
                opacity: fadingIds.has(mem.id) ? 0 : 1,
                transition: 'opacity 0.3s',
              }}
            >
              <span style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap', maxWidth: 200 }}>
                {mem.source_type === 'file' ? '📄' : '📝'} {mem.display_name}
              </span>
              <span style={{ color: '#aaa', fontSize: 9, marginRight: 4 }}>{fmt(mem.created_at)}</span>
              <button
                onClick={() => deleteMemory(mem.id)}
                style={{ background: 'none', border: 'none', cursor: 'pointer', color: '#c00', padding: '0 2px' }}
              >🗑</button>
            </div>
          ))
        )}
      </div>

      <hr style={{ border: 'none', borderTop: '1px solid #eee', margin: '6px 0' }} />

      {/* Section 2: Today's Activity */}
      <div style={{ marginBottom: 10 }}>
        <div style={{ fontWeight: 'bold', marginBottom: 4, color: '#555' }}>📅 Today</div>
        {topApps.length > 0 && (
          <div style={{ marginBottom: 6 }}>
            {topApps.map((app, i) => (
              <div key={i} style={{ marginBottom: 3 }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 10 }}>
                  <span>{app.app_name || app.name}</span>
                  <span style={{ color: '#888' }}>{app.count}</span>
                </div>
                <div style={{ background: '#eee', height: 4, borderRadius: 2 }}>
                  <div style={{
                    background: '#7EB8F7',
                    height: '100%',
                    borderRadius: 2,
                    width: `${(app.count / maxCount) * 100}%`,
                  }} />
                </div>
              </div>
            ))}
          </div>
        )}
        {recentEvents.length > 0 && (
          <div>
            {recentEvents.map((ev, i) => (
              <div key={i} style={{ display: 'flex', gap: 4, fontSize: 10, color: '#555', marginBottom: 2 }}>
                <span style={{ color: '#888', flexShrink: 0 }}>{fmtTime(ev.timestamp)}</span>
                <span style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                  {ev.app_name} — {(ev.raw_content || ev.content || '').slice(0, 40)}
                </span>
              </div>
            ))}
          </div>
        )}
        {!todayData && <div style={{ color: '#aaa', fontSize: 10 }}>Loading...</div>}
      </div>

      <hr style={{ border: 'none', borderTop: '1px solid #eee', margin: '6px 0' }} />

      {/* Section 3: Quick Stats */}
      <div>
        <div style={{ fontWeight: 'bold', marginBottom: 4, color: '#555' }}>📊 Stats</div>
        {fetchError ? (
          <div style={{ color: '#c00', fontSize: 10 }}>Could not reach backend</div>
        ) : statusData ? (
          <div style={{ color: '#555' }}>
            <div>Total events: {statusData.events_total ?? '—'}</div>
            <div>Pinned: {pinned.length}</div>
            {statusData.queue && (
              <div>
                Buffered: {statusData.queue.buffered} | Avg flush: {statusData.queue.avg_flush_time_ms}ms
              </div>
            )}
            {statusData.collectors && (
              <div style={{ marginTop: 4 }}>
                <div>Collectors:</div>
                {Object.entries(statusData.collectors).map(([name, status]) => (
                  <div key={name} style={{ paddingLeft: 8 }}>
                    {collectorDot(status)} {name.replace(/_/g, ' ')}
                  </div>
                ))}
              </div>
            )}
          </div>
        ) : (
          <div style={{ color: '#aaa', fontSize: 10 }}>Loading...</div>
        )}
      </div>
    </div>
  )
}
