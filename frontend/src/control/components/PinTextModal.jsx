import { useState } from 'react'
import { API_BASE } from '../../constants'

const overlay = { position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.4)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 1000 }
const modal = { background: '#fff', borderRadius: 12, padding: 28, width: 400, boxShadow: '0 8px 32px rgba(0,0,0,0.15)' }

export default function PinTextModal({ onClose, onSuccess }) {
  const [label, setLabel] = useState('')
  const [content, setContent] = useState('')
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')

  async function handleSubmit() {
    if (!label.trim() || !content.trim()) { setError('Label and content are required'); return }
    setSaving(true)
    setError('')
    try {
      const resp = await fetch(`${API_BASE}/pin_text`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ label: label.trim(), content: content.trim() }),
      })
      if (!resp.ok) { setError('Failed to pin text'); setSaving(false); return }
      onSuccess?.()
      onClose()
    } catch (e) {
      setError(e.message)
      setSaving(false)
    }
  }

  return (
    <div style={overlay} onClick={e => { if (e.target === e.currentTarget) onClose() }}>
      <div style={modal}>
        <h3 style={{ fontSize: 16, fontWeight: 600, marginBottom: 16, color: '#1a1a2e' }}>Pin Text to Memory</h3>
        <label style={{ display: 'block', fontSize: 13, fontWeight: 600, marginBottom: 4, color: '#333' }}>Label</label>
        <input
          style={{ width: '100%', fontSize: 13, padding: '8px 12px', borderRadius: 6, border: '1px solid #d1d5db', marginBottom: 12, boxSizing: 'border-box' }}
          value={label}
          onChange={e => setLabel(e.target.value)}
          placeholder="e.g. Project Notes"
          autoFocus
        />
        <label style={{ display: 'block', fontSize: 13, fontWeight: 600, marginBottom: 4, color: '#333' }}>Content</label>
        <textarea
          style={{ width: '100%', fontSize: 13, padding: '8px 12px', borderRadius: 6, border: '1px solid #d1d5db', height: 100, resize: 'vertical', boxSizing: 'border-box', fontFamily: 'inherit' }}
          value={content}
          onChange={e => setContent(e.target.value)}
          placeholder="Enter text to pin..."
        />
        {error && <p style={{ color: '#ef4444', fontSize: 12, marginTop: 4 }}>{error}</p>}
        <div style={{ display: 'flex', gap: 10, marginTop: 16, justifyContent: 'flex-end' }}>
          <button onClick={onClose} style={{ padding: '8px 18px', borderRadius: 6, border: '1px solid #d1d5db', background: '#fff', cursor: 'pointer', fontSize: 13 }}>
            Cancel
          </button>
          <button
            onClick={handleSubmit}
            disabled={saving}
            style={{ padding: '8px 18px', borderRadius: 6, border: 'none', background: '#1a1a2e', color: '#fff', cursor: saving ? 'default' : 'pointer', fontSize: 13, fontWeight: 600, opacity: saving ? 0.7 : 1 }}
          >
            {saving ? 'Saving...' : 'Pin'}
          </button>
        </div>
      </div>
    </div>
  )
}
