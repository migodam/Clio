import { useState, useEffect } from 'react'

const API_BASE = 'http://localhost:8765'

// Inline styles
const panelStyle = {
  position: 'fixed', top: 0, left: 0, right: 0, bottom: 0,
  background: 'rgba(255,255,255,0.97)',
  overflowY: 'auto',
  padding: '8px',
  fontSize: 11,
  zIndex: 100,
  boxSizing: 'border-box',
}
const sectionStyle = { marginBottom: 10 }
const labelStyle = { display: 'block', fontWeight: 'bold', marginBottom: 2, fontSize: 11 }
const inputStyle = {
  width: '100%', fontSize: 11, padding: '2px 4px',
  boxSizing: 'border-box', borderRadius: 3, border: '1px solid #ccc',
}
const btnStyle = { fontSize: 11, padding: '2px 8px', borderRadius: 3, cursor: 'pointer' }
const hrStyle = { border: 'none', borderTop: '1px solid #ddd', margin: '8px 0' }

export default function Settings({ onClose }) {
  // LLM backend
  const [llmMode, setLlmMode] = useState('local')
  const [ollamaUrl, setOllamaUrl] = useState('http://localhost:11434')
  const [llmModel, setLlmModel] = useState('qwen3:8b')
  const [apiBaseUrl, setApiBaseUrl] = useState('')
  const [apiKey, setApiKey] = useState('')
  const [apiModelName, setApiModelName] = useState('')

  // Embedding
  const [embedModel, setEmbedModel] = useState('')

  // Watch dirs
  const [watchDirs, setWatchDirs] = useState('')

  // Pinned memory
  const [pinnedMemories, setPinnedMemories] = useState([])
  const [memoryError, setMemoryError] = useState('')

  // Drop zone
  const [dropActive, setDropActive] = useState(false)
  const [dropMsg, setDropMsg] = useState('')

  // Connection test
  const [connStatus, setConnStatus] = useState('')

  // Save feedback
  const [saveMsg, setSaveMsg] = useState('')

  useEffect(() => {
    fetchStatus()
    fetchPinnedMemories()
  }, [])

  async function fetchStatus() {
    try {
      const resp = await fetch(`${API_BASE}/status`)
      if (!resp.ok) return
      const data = await resp.json()
      if (data.mode) setLlmMode(data.mode)
      if (data.llm) {
        if (data.llm.llm_model) setLlmModel(data.llm.llm_model)
        if (data.llm.embed_model) setEmbedModel(data.llm.embed_model)
        if (data.llm.base_url && data.llm.base_url !== '(not set)') setApiBaseUrl(data.llm.base_url)
        if (data.llm.model && data.mode === 'api') setApiModelName(data.llm.model)
      }
    } catch (_) {
      // silently ignore — backend may not be running
    }
  }

  async function fetchPinnedMemories() {
    try {
      const resp = await fetch(`${API_BASE}/memory/pinned`)
      if (!resp.ok) {
        setMemoryError('Failed to load pinned memories')
        return
      }
      const data = await resp.json()
      setPinnedMemories(data)
      setMemoryError('')
    } catch (_) {
      setMemoryError('Cannot reach backend')
    }
  }

  async function deleteMemory(id) {
    try {
      const resp = await fetch(`${API_BASE}/memory/${id}`, { method: 'DELETE' })
      if (resp.ok) {
        fetchPinnedMemories()
      }
    } catch (_) {
      setMemoryError('Delete failed')
    }
  }

  async function testConnection() {
    setConnStatus('Testing...')
    try {
      const resp = await fetch(`${API_BASE}/status`)
      if (resp.ok) {
        const data = await resp.json()
        if (data.llm && data.llm.ok) {
          setConnStatus('✓ Connected')
        } else {
          const err = data.llm?.error || 'LLM not ready'
          setConnStatus(`✗ ${err}`)
        }
      } else {
        setConnStatus('✗ HTTP ' + resp.status)
      }
    } catch (e) {
      setConnStatus('✗ ' + e.message)
    }
  }

  async function handleSave() {
    setSaveMsg('Saving...')
    const payload = {}
    if (llmMode) payload.LLM_MODE = llmMode
    if (llmMode === 'local') {
      if (ollamaUrl) payload.OLLAMA_BASE_URL = ollamaUrl
      if (llmModel) payload.LLM_MODEL = llmModel
    } else {
      if (apiBaseUrl) payload.API_BASE_URL = apiBaseUrl
      if (apiKey) payload.API_KEY = apiKey
      if (apiModelName) payload.LLM_MODEL = apiModelName
    }
    if (watchDirs !== '') payload.WATCH_DIRS = watchDirs.split('\n').join(',')

    try {
      const resp = await fetch(`${API_BASE}/settings`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      })
      if (!resp.ok) {
        setSaveMsg('✗ Save failed')
        return
      }
      const data = await resp.json()
      if (data.restart_required) {
        setSaveMsg('Restart required to apply changes')
      } else {
        setSaveMsg('Saved!')
      }
    } catch (e) {
      setSaveMsg('✗ ' + e.message)
    }
  }

  function handleDragOver(e) {
    e.preventDefault()
    setDropActive(true)
  }

  function handleDragLeave() {
    setDropActive(false)
  }

  async function handleDrop(e) {
    e.preventDefault()
    setDropActive(false)
    const files = e.dataTransfer.files
    if (!files || files.length === 0) return
    const file = files[0]
    setDropMsg(`Pinning ${file.name}...`)
    try {
      const formData = new FormData()
      formData.append('file', file)
      const resp = await fetch(`${API_BASE}/pin_file`, {
        method: 'POST',
        body: formData,
      })
      if (resp.ok) {
        setDropMsg(`✓ Pinned ${file.name}`)
        fetchPinnedMemories()
      } else {
        setDropMsg(`✗ Failed to pin ${file.name}`)
      }
    } catch (e) {
      setDropMsg('✗ ' + e.message)
    }
  }

  return (
    <div style={panelStyle}>
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8 }}>
        <span style={{ fontWeight: 'bold', fontSize: 12 }}>⚙️ Settings</span>
        <button onClick={onClose} style={{ ...btnStyle, background: 'none', border: 'none', fontSize: 14, padding: '0 2px' }}>×</button>
      </div>

      <hr style={hrStyle} />

      {/* LLM Backend */}
      <div style={sectionStyle}>
        <span style={{ ...labelStyle, display: 'block' }}>LLM Backend</span>
        <div style={{ display: 'flex', gap: 8, marginBottom: 6 }}>
          <label style={{ fontSize: 11, cursor: 'pointer' }}>
            <input
              type="radio"
              name="llmMode"
              value="local"
              checked={llmMode === 'local'}
              onChange={() => setLlmMode('local')}
              style={{ marginRight: 3 }}
            />
            Local (Ollama)
          </label>
          <label style={{ fontSize: 11, cursor: 'pointer' }}>
            <input
              type="radio"
              name="llmMode"
              value="api"
              checked={llmMode === 'api'}
              onChange={() => setLlmMode('api')}
              style={{ marginRight: 3 }}
            />
            API
          </label>
        </div>

        {llmMode === 'local' && (
          <>
            <label style={labelStyle}>Ollama URL</label>
            <input
              style={{ ...inputStyle, marginBottom: 4 }}
              value={ollamaUrl}
              onChange={e => setOllamaUrl(e.target.value)}
            />
            <label style={labelStyle}>LLM Model</label>
            <input
              style={{ ...inputStyle, marginBottom: 4 }}
              value={llmModel}
              onChange={e => setLlmModel(e.target.value)}
            />
          </>
        )}

        {llmMode === 'api' && (
          <>
            <label style={labelStyle}>Base URL</label>
            <input
              style={{ ...inputStyle, marginBottom: 4 }}
              value={apiBaseUrl}
              onChange={e => setApiBaseUrl(e.target.value)}
            />
            <label style={labelStyle}>API Key</label>
            <input
              type="password"
              style={{ ...inputStyle, marginBottom: 4 }}
              value={apiKey}
              onChange={e => setApiKey(e.target.value)}
            />
            <label style={labelStyle}>Model Name</label>
            <input
              style={{ ...inputStyle, marginBottom: 4 }}
              value={apiModelName}
              onChange={e => setApiModelName(e.target.value)}
            />
          </>
        )}

        <div style={{ display: 'flex', alignItems: 'center', gap: 6, marginTop: 4 }}>
          <button style={btnStyle} onClick={testConnection}>Test Connection</button>
          {connStatus && (
            <span style={{ fontSize: 10, color: connStatus.startsWith('✓') ? 'green' : connStatus === 'Testing...' ? '#666' : 'red' }}>
              {connStatus}
            </span>
          )}
        </div>
      </div>

      <hr style={hrStyle} />

      {/* Embedding */}
      <div style={sectionStyle}>
        <span style={labelStyle}>Embedding</span>
        <p style={{ fontSize: 10, color: '#555', margin: '2px 0' }}>
          Embedding always runs locally via BGE-M3 for privacy.
        </p>
        {embedModel && (
          <p style={{ fontSize: 10, color: '#333', margin: '2px 0' }}>
            Current model: <strong>{embedModel}</strong>
          </p>
        )}
      </div>

      <hr style={hrStyle} />

      {/* Pinned Memory */}
      <div style={sectionStyle}>
        <span style={labelStyle}>Pinned Memory</span>
        {memoryError && <p style={{ fontSize: 10, color: 'red', margin: '2px 0' }}>{memoryError}</p>}
        {pinnedMemories.length === 0 && !memoryError && (
          <p style={{ fontSize: 10, color: '#888', margin: '2px 0' }}>No pinned memories</p>
        )}
        <div style={{ maxHeight: 60, overflowY: 'auto', marginBottom: 4 }}>
          {pinnedMemories.map(mem => (
            <div
              key={mem.id}
              style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 2 }}
            >
              <span style={{ fontSize: 10, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap', maxWidth: 110 }}>
                {mem.display_name || mem.label || `Memory ${mem.id}`}
              </span>
              <button
                onClick={() => deleteMemory(mem.id)}
                style={{ ...btnStyle, padding: '0 4px', fontSize: 11, color: '#c00', background: 'none', border: 'none' }}
              >
                ×
              </button>
            </div>
          ))}
        </div>

        {/* Drop zone */}
        <div
          onDragOver={handleDragOver}
          onDragLeave={handleDragLeave}
          onDrop={handleDrop}
          style={{
            border: `1px dashed ${dropActive ? '#4a90d9' : '#aaa'}`,
            borderRadius: 4,
            padding: '4px',
            textAlign: 'center',
            fontSize: 10,
            color: dropActive ? '#4a90d9' : '#888',
            background: dropActive ? '#f0f7ff' : 'transparent',
            cursor: 'default',
          }}
        >
          {dropMsg || 'Drop file to pin'}
        </div>
      </div>

      <hr style={hrStyle} />

      {/* Pet Skin */}
      <div style={sectionStyle}>
        <span style={labelStyle}>Pet Skin</span>
        <select style={{ ...inputStyle, marginBottom: 2 }} disabled>
          <option value="default">Default</option>
        </select>
        <p style={{ fontSize: 10, color: '#aaa', margin: '2px 0' }}>(More skins coming in Phase 3)</p>
      </div>

      <hr style={hrStyle} />

      {/* Watch Directories */}
      <div style={sectionStyle}>
        <span style={labelStyle}>Watch Directories</span>
        <textarea
          style={{ ...inputStyle, height: 40, resize: 'vertical', fontFamily: 'inherit' }}
          value={watchDirs}
          onChange={e => setWatchDirs(e.target.value)}
          placeholder="One directory per line"
        />
        <p style={{ fontSize: 10, color: '#888', margin: '2px 0' }}>Changes take effect after restart</p>
      </div>

      <hr style={hrStyle} />

      {/* Save */}
      <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
        <button style={{ ...btnStyle, background: '#4a90d9', color: '#fff', border: 'none' }} onClick={handleSave}>
          Save
        </button>
        {saveMsg && (
          <span style={{
            fontSize: 10,
            color: saveMsg.startsWith('✗') ? 'red' : saveMsg.startsWith('Restart') ? '#e67e00' : 'green',
          }}>
            {saveMsg}
          </span>
        )}
      </div>
    </div>
  )
}
