import { useState, useEffect } from 'react'
import EventsChart from '../components/EventsChart'
import RecentFiles from '../components/RecentFiles'
import { API_BASE } from '../../constants'

const cardStyle = { background: '#fff', borderRadius: 12, padding: 24, boxShadow: '0 1px 4px rgba(0,0,0,0.08)', marginBottom: 24 }

const getToday = () => new Date().toLocaleDateString('en-CA')

export default function ActivityPage() {
  const [startDate, setStartDate] = useState(getToday)
  const [endDate, setEndDate] = useState(getToday)
  const [byType, setByType] = useState({})
  const [totalEvents, setTotalEvents] = useState(0)
  const [recentEvents, setRecentEvents] = useState([])
  const [loading, setLoading] = useState(true)
  const [fetchError, setFetchError] = useState(null)

  async function fetchData(start, end) {
    const todayStr = new Date().toLocaleDateString('en-CA')
    setLoading(true)
    setFetchError(null)
    try {
      const url = start === end && start === todayStr
        ? `${API_BASE}/events/today`
        : `${API_BASE}/events/range?start=${start}&end=${end}`
      const r = await fetch(url)
      const data = await r.json()
      setByType(data.by_type || {})
      setTotalEvents(data.total_events || 0)
      setRecentEvents((data.events || []).slice(0, 20))
    } catch (e) { setFetchError('Failed to load events'); setLoading(false) }
    setLoading(false)
  }

  useEffect(() => { fetchData(getToday(), getToday()) }, [])

  function handleApply() {
    if (startDate > endDate) return
    fetchData(startDate, endDate)
  }

  function formatTime(ts) {
    if (!ts) return ''
    const d = new Date(ts * 1000)
    return d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
  }

  return (
    <div>
      <h1 style={{ fontSize: 24, fontWeight: 700, marginBottom: 24, color: '#1a1a2e' }}>Activity</h1>

      {/* Date Range Picker */}
      <div style={{ ...cardStyle, display: 'flex', alignItems: 'center', gap: 12, flexWrap: 'wrap' }}>
        <label style={{ fontSize: 13, color: '#555' }}>From</label>
        <input type="date" value={startDate} max={getToday()} onChange={e => setStartDate(e.target.value)}
          style={{ fontSize: 13, padding: '6px 10px', borderRadius: 6, border: '1px solid #d1d5db' }} />
        <label style={{ fontSize: 13, color: '#555' }}>To</label>
        <input type="date" value={endDate} max={getToday()} onChange={e => setEndDate(e.target.value)}
          style={{ fontSize: 13, padding: '6px 10px', borderRadius: 6, border: '1px solid #d1d5db' }} />
        <button onClick={handleApply}
          style={{ background: '#1a1a2e', color: '#fff', border: 'none', borderRadius: 6, padding: '6px 16px', fontSize: 13, cursor: 'pointer' }}>
          Apply
        </button>
        <span style={{ fontSize: 12, color: '#888' }}>{loading ? 'Loading...' : `${totalEvents} events`}</span>
      </div>

      {/* Events Chart */}
      <div style={cardStyle}>
        <h2 style={{ fontSize: 15, fontWeight: 600, marginBottom: 16, color: '#333' }}>Events by Type</h2>
        {fetchError && <p style={{ color: '#ef4444', fontSize: 13 }}>{fetchError}</p>}
        <EventsChart data={byType} />
      </div>

      {/* Recent Events Timeline */}
      <div style={cardStyle}>
        <h2 style={{ fontSize: 15, fontWeight: 600, marginBottom: 16, color: '#333' }}>Recent Events</h2>
        {recentEvents.length === 0 ? (
          <p style={{ color: '#aaa', fontSize: 13 }}>No events in this period</p>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
            {recentEvents.map((ev, i) => (
              <div key={ev.id ?? i} style={{ display: 'flex', gap: 12, fontSize: 12, padding: '4px 0', borderBottom: '1px solid #f5f5f5' }}>
                <span style={{ color: '#999', flexShrink: 0, width: 45 }}>{formatTime(ev.timestamp)}</span>
                <span style={{ color: '#666', flexShrink: 0, width: 90, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{ev.app_name || ''}</span>
                <span style={{ color: '#333', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                  {(ev.raw_content || ev.content || '').slice(0, 80)}
                </span>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Recent Files */}
      <div style={cardStyle}>
        <h2 style={{ fontSize: 15, fontWeight: 600, marginBottom: 16, color: '#333' }}>Recent Files</h2>
        <RecentFiles />
      </div>
    </div>
  )
}
