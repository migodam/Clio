const colors = {
  ok: '#22c55e',
  running: '#22c55e',
  disabled: '#94a3b8',
  unavailable: '#f59e0b',
  stopped: '#ef4444',
  not_started: '#94a3b8',
  error: '#ef4444',
}

export default function StatusBadge({ status, label }) {
  const color = colors[status] || '#94a3b8'
  return (
    <span style={{ display: 'inline-flex', alignItems: 'center', gap: 6 }}>
      <span
        style={{
          width: 8,
          height: 8,
          borderRadius: '50%',
          background: color,
          display: 'inline-block',
        }}
      />
      <span style={{ fontSize: 13, color: '#555' }}>{label || status}</span>
    </span>
  )
}
