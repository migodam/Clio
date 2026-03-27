import { useState, useEffect } from 'react'
import PinTextModal from '../components/PinTextModal'
import { API_BASE } from '../../constants'

const cardStyle = { background: '#fff', borderRadius: 12, padding: 24, boxShadow: '0 1px 4px rgba(0,0,0,0.08)' }

export default function MemoryPage() {
  const [items, setItems] = useState([])
  const [loading, setLoading] = useState(true)
  const [showModal, setShowModal] = useState(false)
  const [fadingIds, setFadingIds] = useState(new Set())
  const [dropActive, setDropActive] = useState(false)
  const [dropMsg, setDropMsg] = useState('')
  const [fetchError, setFetchError] = useState(null)

  async function fetchMemory() {
    setFetchError(null)
    try {
      const r = await fetch(`${API_BASE}/memory/pinned`)
      const data = await r.json()
      setItems(data.items ?? (Array.isArray(data) ? data : []))
    } catch (_) { setFetchError('Failed to load memories') }
    setLoading(false)
  }

  useEffect(() => { fetchMemory() }, [])

  async function handleDelete(id) {
    setFadingIds(prev => new Set([...prev, id]))
    setTimeout(async () => {
      try {
        await fetch(`${API_BASE}/memory/${id}`, { method: 'DELETE' })
        setItems(prev => prev.filter(m => m.id !== id))
        setFadingIds(prev => { const s = new Set(prev); s.delete(id); return s })
      } catch (_) {}
    }, 300)
  }

  function handleDragOver(e) { e.preventDefault(); setDropActive(true) }
  function handleDragLeave() { setDropActive(false) }
  async function handleDrop(e) {
    e.preventDefault()
    setDropActive(false)
    const file = e.dataTransfer.files?.[0]
    if (!file) return
    setDropMsg(`Pinning ${file.name}...`)
    const formData = new FormData()
    formData.append('file', file)
    try {
      const resp = await fetch(`${API_BASE}/pin_file`, { method: 'POST', body: formData })
      if (resp.ok) {
        setDropMsg(`Pinned ${file.name}`)
        setTimeout(() => setDropMsg(''), 3000)
        fetchMemory()
      } else {
        setDropMsg(`Failed to pin ${file.name}`)
        setTimeout(() => setDropMsg(''), 3000)
      }
    } catch (e) { setDropMsg('Error: ' + e.message) }
  }

  return (
    <div>
      <div style={{ display: 'flex', alignItems: 'center', gap: 16, marginBottom: 24 }}>
        <h1 style={{ fontSize: 24, fontWeight: 700, color: '#1a1a2e', flex: 1 }}>Pinned Memories</h1>
        <button
          onClick={() => setShowModal(true)}
          style={{ background: '#1a1a2e', color: '#fff', border: 'none', borderRadius: 8, padding: '8px 18px', fontSize: 13, cursor: 'pointer', fontWeight: 600 }}
        >
          + Pin Text
        </button>
        {/* Small drop zone */}
        <div
          onDragOver={handleDragOver}
          onDragLeave={handleDragLeave}
          onDrop={handleDrop}
          style={{
            width: 200, border: `2px dashed ${dropActive ? '#7EB8F7' : '#d1d5db'}`,
            borderRadius: 8, padding: '8px 12px', fontSize: 12, color: dropActive ? '#7EB8F7' : '#999',
            background: dropActive ? '#f0f7ff' : '#fafafa', textAlign: 'center', cursor: 'default',
          }}
        >
          {dropMsg || 'Drop file to pin'}
        </div>
      </div>

      <div style={cardStyle}>
        {fetchError && <p style={{ color: '#ef4444', fontSize: 13 }}>{fetchError}</p>}
        {loading ? (
          <p style={{ color: '#888', fontSize: 13 }}>Loading...</p>
        ) : items.length === 0 ? (
          <p style={{ color: '#aaa', fontSize: 13, textAlign: 'center', padding: '32px 0' }}>
            Drop files or pin text to build your memory
          </p>
        ) : (
          <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 13 }}>
            <thead>
              <tr style={{ borderBottom: '2px solid #f0f0f0', color: '#888', fontSize: 12 }}>
                <th style={{ padding: '8px 12px', textAlign: 'left', fontWeight: 600 }}>Name</th>
                <th style={{ padding: '8px 12px', textAlign: 'left', fontWeight: 600 }}>Type</th>
                <th style={{ padding: '8px 12px', textAlign: 'left', fontWeight: 600 }}>Date Added</th>
                <th style={{ padding: '8px 12px', textAlign: 'left', fontWeight: 600 }}></th>
              </tr>
            </thead>
            <tbody>
              {items.map(mem => (
                <tr
                  key={mem.id}
                  style={{
                    borderBottom: '1px solid #f5f5f5',
                    opacity: fadingIds.has(mem.id) ? 0 : 1,
                    transition: 'opacity 0.3s',
                  }}
                >
                  <td style={{ padding: '10px 12px', maxWidth: 200, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                    {mem.display_name || mem.label || `Memory ${mem.id}`}
                  </td>
                  <td style={{ padding: '10px 12px', color: '#666' }}>{mem.source_type || mem.type || '\u2014'}</td>
                  <td style={{ padding: '10px 12px', color: '#999' }}>
                    {mem.created_at ? new Date(mem.created_at * 1000).toLocaleDateString() : '\u2014'}
                  </td>
                  <td style={{ padding: '10px 12px' }}>
                    <button
                      onClick={() => handleDelete(mem.id)}
                      disabled={fadingIds.has(mem.id)}
                      style={{ background: 'none', border: 'none', color: fadingIds.has(mem.id) ? '#ccc' : '#ef4444', cursor: fadingIds.has(mem.id) ? 'default' : 'pointer', fontSize: 16, padding: '0 4px', lineHeight: 1 }}
                      title="Delete"
                    >
                      &times;
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      {showModal && (
        <PinTextModal
          onClose={() => setShowModal(false)}
          onSuccess={() => { fetchMemory() }}
        />
      )}
    </div>
  )
}
