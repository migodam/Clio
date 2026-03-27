import { useEffect, useState } from 'react'
import { clearDebugLogs, subscribeDebugLogs } from '../../debugLog'

function timeLabel(ts) {
  const date = new Date(ts)
  if (Number.isNaN(date.getTime())) return '--:--:--'
  return date.toLocaleTimeString()
}

function levelColor(level) {
  if (level === 'error') return '#b91c1c'
  if (level === 'warn') return '#b45309'
  return '#0f172a'
}

export default function DebugPanel() {
  const [logs, setLogs] = useState([])
  const [collapsed, setCollapsed] = useState(false)

  useEffect(() => subscribeDebugLogs(setLogs), [])

  return (
    <section
      style={{
        marginTop: 24,
        background: '#0f172a',
        color: '#e2e8f0',
        borderRadius: 14,
        padding: 16,
        boxShadow: '0 12px 30px rgba(15,23,42,0.18)',
      }}
    >
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: collapsed ? 0 : 12 }}>
        <div>
          <div style={{ fontSize: 14, fontWeight: 700 }}>Frontend Debug Output</div>
          {!collapsed && <div style={{ fontSize: 12, color: '#94a3b8', marginTop: 2 }}>Pet launch, backend control, Tauri events and frontend errors appear here.</div>}
        </div>
        <div style={{ display: 'flex', gap: 8 }}>
          <button
            onClick={() => setCollapsed((value) => !value)}
            style={{ border: 'none', borderRadius: 8, padding: '8px 12px', cursor: 'pointer', background: '#334155', color: '#fff' }}
          >
            {collapsed ? 'Expand' : 'Collapse'}
          </button>
          <button
            onClick={() => clearDebugLogs()}
            style={{ border: 'none', borderRadius: 8, padding: '8px 12px', cursor: 'pointer', background: '#1d4ed8', color: '#fff' }}
          >
            Clear
          </button>
        </div>
      </div>

      {!collapsed && (
        <div
          style={{
            maxHeight: 260,
            overflowY: 'auto',
            display: 'flex',
            flexDirection: 'column',
            gap: 8,
            fontFamily: 'Consolas, Monaco, monospace',
            fontSize: 12,
          }}
        >
          {logs.length === 0 ? (
            <div style={{ color: '#94a3b8' }}>No frontend logs yet.</div>
          ) : (
            logs.map((log) => (
              <div
                key={log.id}
                style={{
                  background: 'rgba(15,23,42,0.72)',
                  border: '1px solid rgba(148,163,184,0.2)',
                  borderRadius: 10,
                  padding: '8px 10px',
                }}
              >
                <div style={{ display: 'flex', gap: 8, alignItems: 'center', marginBottom: 4 }}>
                  <span style={{ color: '#93c5fd' }}>{timeLabel(log.ts)}</span>
                  <span style={{ color: levelColor(log.level), background: 'rgba(255,255,255,0.92)', padding: '1px 6px', borderRadius: 999 }}>{log.level}</span>
                  <span style={{ color: '#94a3b8' }}>{log.source}</span>
                </div>
                <div style={{ whiteSpace: 'pre-wrap', lineHeight: 1.45 }}>{log.message}</div>
              </div>
            ))
          )}
        </div>
      )}
    </section>
  )
}
