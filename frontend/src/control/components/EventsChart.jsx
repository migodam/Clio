export default function EventsChart({ data }) {
  // data: { [eventType]: count }
  const entries = Object.entries(data || {}).sort((a, b) => b[1] - a[1])
  const max = entries[0]?.[1] || 1
  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
      {entries.map(([type, count]) => (
        <div key={type} style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
          <span style={{ width: 110, fontSize: 12, color: '#555', textAlign: 'right', flexShrink: 0 }}>{type}</span>
          <div style={{ flex: 1, background: '#e2e8f0', borderRadius: 4, height: 18 }}>
            <div style={{ width: `${(count / max) * 100}%`, background: '#7EB8F7', height: '100%', borderRadius: 4, minWidth: 2 }} />
          </div>
          <span style={{ fontSize: 12, color: '#333', width: 40, textAlign: 'right', flexShrink: 0 }}>{count}</span>
        </div>
      ))}
      {entries.length === 0 && <p style={{ color: '#aaa', fontSize: 13 }}>No events in this period</p>}
    </div>
  )
}
