import { useState, useEffect, useRef, useCallback } from 'react'
import { API_BASE } from '../constants'

function fmt(isoOrSeconds) {
  if (!isoOrSeconds) return '--'
  const value =
    typeof isoOrSeconds === 'string' && isoOrSeconds.includes('T')
      ? isoOrSeconds
      : isoOrSeconds * 1000
  return new Date(value).toLocaleDateString()
}

function fmtTime(seconds) {
  if (!seconds) return '--'
  return new Date(seconds * 1000).toTimeString().slice(0, 5)
}

function collectorDot(status) {
  if (status === 'running') return 'green'
  if (status === 'disabled') return 'gray'
  if (status === 'unavailable') return 'orange'
  return 'red'
}

export default function MemoryPanel({ show, onClose }) {
  const [pinned, setPinned] = useState([])
  const [todayData, setTodayData] = useState(null)
  const [statusData, setStatusData] = useState(null)
  const [fadingIds, setFadingIds] = useState(new Set())
  const [fetchError, setFetchError] = useState(false)
  const panelRef = useRef(null)
  const deleteTimerRef = useRef(null)

  const fetchAll = useCallback(async () => {
    setFetchError(false)
    try {
      const [pinnedResp, todayResp, statusResp] = await Promise.all([
        fetch(`${API_BASE}/memory/pinned`).then((r) => r.json()),
        fetch(`${API_BASE}/events/today`).then((r) => r.json()),
        fetch(`${API_BASE}/status`).then((r) => r.json()),
      ])
      setPinned(pinnedResp.items || [])
      setTodayData(todayResp)
      setStatusData(statusResp)
    } catch {
      setFetchError(true)
    }
  }, [])

  useEffect(() => {
    if (!show) return
    fetchAll()
  }, [show, fetchAll])

  useEffect(() => () => {
    if (deleteTimerRef.current) clearTimeout(deleteTimerRef.current)
  }, [])

  useEffect(() => {
    if (!show) return
    const handleMouseDown = (event) => {
      if (panelRef.current && !panelRef.current.contains(event.target)) onClose()
    }
    document.addEventListener('mousedown', handleMouseDown)
    return () => document.removeEventListener('mousedown', handleMouseDown)
  }, [show, onClose])

  useEffect(() => {
    if (!show) return
    const handleEscape = (event) => {
      if (event.key === 'Escape') onClose()
    }
    document.addEventListener('keydown', handleEscape)
    return () => document.removeEventListener('keydown', handleEscape)
  }, [show, onClose])

  async function deleteMemory(id) {
    setFadingIds((prev) => new Set([...prev, id]))
    try {
      const resp = await fetch(`${API_BASE}/memory/${id}`, { method: 'DELETE' })
      if (resp.ok) {
        deleteTimerRef.current = setTimeout(() => {
          setPinned((prev) => prev.filter((item) => item.id !== id))
          setFadingIds((prev) => {
            const next = new Set(prev)
            next.delete(id)
            return next
          })
        }, 300)
      } else {
        setFadingIds((prev) => {
          const next = new Set(prev)
          next.delete(id)
          return next
        })
      }
    } catch {
      setFadingIds((prev) => {
        const next = new Set(prev)
        next.delete(id)
        return next
      })
    }
  }

  if (!show) return null

  const topApps = todayData?.top_apps?.slice(0, 3) || []
  const maxCount = topApps[0]?.count || 1
  const recentEvents = todayData?.events?.slice(0, 5) || []

  return (
    <div
      ref={panelRef}
      style={{
        position: 'fixed',
        right: 8,
        top: 8,
        width: 300,
        maxHeight: '90vh',
        overflowY: 'auto',
        background: 'rgba(255,255,255,0.97)',
        borderRadius: 8,
        padding: 10,
        fontSize: 11,
        zIndex: 50,
        boxSizing: 'border-box',
        boxShadow: '0 2px 12px rgba(0,0,0,0.15)',
      }}
    >
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8 }}>
        <strong>Memory</strong>
        <button onClick={onClose} style={{ background: 'none', border: 'none', cursor: 'pointer', fontSize: 14 }}>
          x
        </button>
      </div>

      <div style={{ marginBottom: 10 }}>
        <div style={{ fontWeight: 'bold', marginBottom: 4, color: '#555' }}>Pinned</div>
        {pinned.length === 0 ? (
          <div style={{ color: '#aaa', fontSize: 10 }}>Drop files on the pet to pin them.</div>
        ) : (
          pinned.map((mem) => (
            <div
              key={mem.id}
              style={{
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                marginBottom: 3,
                padding: '2px 0',
                opacity: fadingIds.has(mem.id) ? 0 : 1,
                transition: 'opacity 0.3s',
              }}
            >
              <span style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap', maxWidth: 190 }}>
                {mem.source_type === 'file' ? '[file]' : '[text]'} {mem.display_name}
              </span>
              <span style={{ color: '#aaa', fontSize: 9, marginRight: 4 }}>{fmt(mem.created_at)}</span>
              <button
                onClick={() => deleteMemory(mem.id)}
                style={{ background: 'none', border: 'none', cursor: 'pointer', color: '#c00', padding: '0 2px' }}
              >
                x
              </button>
            </div>
          ))
        )}
      </div>

      <hr style={{ border: 'none', borderTop: '1px solid #eee', margin: '6px 0' }} />

      <div style={{ marginBottom: 10 }}>
        <div style={{ fontWeight: 'bold', marginBottom: 4, color: '#555' }}>Today</div>
        {topApps.length > 0 && (
          <div style={{ marginBottom: 6 }}>
            {topApps.map((app, index) => (
              <div key={`${app.app_name}-${index}`} style={{ marginBottom: 3 }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 10 }}>
                  <span>{app.app_name}</span>
                  <span style={{ color: '#888' }}>{app.count}</span>
                </div>
                <div style={{ background: '#eee', height: 4, borderRadius: 2 }}>
                  <div
                    style={{
                      background: '#7EB8F7',
                      height: '100%',
                      borderRadius: 2,
                      width: `${(app.count / maxCount) * 100}%`,
                    }}
                  />
                </div>
              </div>
            ))}
          </div>
        )}
        {recentEvents.length > 0 && (
          <div>
            {recentEvents.map((ev, index) => (
              <div key={ev.id || index} style={{ display: 'flex', gap: 4, fontSize: 10, color: '#555', marginBottom: 2 }}>
                <span style={{ color: '#888', flexShrink: 0 }}>{fmtTime(ev.timestamp)}</span>
                <span style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                  {ev.app_name || 'app'} - {(ev.raw_content || ev.content || '').slice(0, 40)}
                </span>
              </div>
            ))}
          </div>
        )}
        {!todayData && <div style={{ color: '#aaa', fontSize: 10 }}>Loading...</div>}
      </div>

      <hr style={{ border: 'none', borderTop: '1px solid #eee', margin: '6px 0' }} />

      <div>
        <div style={{ fontWeight: 'bold', marginBottom: 4, color: '#555' }}>Stats</div>
        {fetchError ? (
          <div style={{ color: '#c00', fontSize: 10 }}>Could not reach backend</div>
        ) : statusData ? (
          <div style={{ color: '#555' }}>
            <div>Total events: {statusData.events_total ?? '--'}</div>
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
                    <span style={{ color: collectorDot(status) }}>●</span> {name.replace(/_/g, ' ')}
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
