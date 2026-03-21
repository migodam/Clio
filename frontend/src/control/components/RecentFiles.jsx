import { useState, useEffect } from 'react'
import { API_BASE } from '../../constants'

export default function RecentFiles() {
  const [files, setFiles] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    fetch(`${API_BASE}/files/recent?limit=20`)
      .then(r => r.json())
      .then(data => { setFiles(Array.isArray(data) ? data : data.files ?? []); setLoading(false) })
      .catch(() => setLoading(false))
  }, [])

  if (loading) return <div style={{ color: '#888', fontSize: 13 }}>Loading files...</div>
  if (files.length === 0) return <div style={{ color: '#aaa', fontSize: 13 }}>No recent files</div>

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
      {files.map((f, i) => (
        <div key={f.id ?? i} style={{ display: 'flex', alignItems: 'center', gap: 12, padding: '6px 0', borderBottom: '1px solid #f0f0f0' }}>
          <span style={{ fontSize: 13, flex: 1, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
            {f.filename || f.name || 'Unknown'}
          </span>
          <span style={{ fontSize: 11, color: '#999', flexShrink: 0 }}>{f.file_type || f.type || ''}</span>
          <span style={{ fontSize: 11, color: '#bbb', flexShrink: 0 }}>
            {f.modified_at ? new Date(f.modified_at).toLocaleDateString() : ''}
          </span>
        </div>
      ))}
    </div>
  )
}
