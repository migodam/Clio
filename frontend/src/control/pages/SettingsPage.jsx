import { useState, useEffect } from 'react'
import { API_BASE } from '../../constants'

const card = { background: '#fff', borderRadius: 12, padding: 24, boxShadow: '0 1px 4px rgba(0,0,0,0.08)', marginBottom: 24 }
const labelStyle = { display: 'block', fontSize: 13, fontWeight: 600, color: '#333', marginBottom: 6 }
const inputStyle = { width: '100%', fontSize: 13, padding: '8px 12px', borderRadius: 6, border: '1px solid #d1d5db', boxSizing: 'border-box', outline: 'none' }
const descStyle = { fontSize: 12, color: '#888', marginTop: 4 }

export default function SettingsPage() {
  const [llmMode, setLlmMode] = useState('local')
  const [ollamaUrl, setOllamaUrl] = useState('http://localhost:11434')
  const [llmModel, setLlmModel] = useState('qwen3:8b')
  const [apiBaseUrl, setApiBaseUrl] = useState('')
  const [apiKey, setApiKey] = useState('')
  const [apiModelName, setApiModelName] = useState('')
  const [embedModel, setEmbedModel] = useState('bge-m3')
  const [watchDirs, setWatchDirs] = useState('')
  const [screenpipeUrl, setScreenpipeUrl] = useState('http://localhost:3030')
  const [topK, setTopK] = useState(5)
  const [pinnedWeight, setPinnedWeight] = useState(1.5)
  const [batchInterval, setBatchInterval] = useState(300)
  const [batchSize, setBatchSize] = useState(50)
  const [backendPort, setBackendPort] = useState(8765)
  const [llmTimeout, setLlmTimeout] = useState(30)
  const [availableModels, setAvailableModels] = useState([])
  const [saveMsg, setSaveMsg] = useState('')

  useEffect(() => {
    // Load current settings from backend
    fetch(`${API_BASE}/settings`)
      .then(r => r.json())
      .then(data => {
        if (data.LLM_MODE) setLlmMode(data.LLM_MODE)
        if (data.OLLAMA_BASE_URL) setOllamaUrl(data.OLLAMA_BASE_URL)
        if (data.LLM_MODEL) setLlmModel(data.LLM_MODEL)
        if (data.LLM_TIMEOUT) setLlmTimeout(data.LLM_TIMEOUT)
        if (data.EMBED_MODEL) setEmbedModel(data.EMBED_MODEL)
        if (data.API_BASE_URL) setApiBaseUrl(data.API_BASE_URL)
        if (data.WATCH_DIRS) setWatchDirs(data.WATCH_DIRS.split(',').join('\n'))
        if (data.SCREENPIPE_URL) setScreenpipeUrl(data.SCREENPIPE_URL)
        if (data.TOP_K) setTopK(data.TOP_K)
        if (data.PINNED_WEIGHT) setPinnedWeight(data.PINNED_WEIGHT)
        if (data.EMBED_BATCH_INTERVAL) setBatchInterval(data.EMBED_BATCH_INTERVAL)
        if (data.EMBED_BATCH_SIZE) setBatchSize(data.EMBED_BATCH_SIZE)
        if (data.BACKEND_PORT) setBackendPort(data.BACKEND_PORT)
      })
      .catch(() => {})

    // Fetch available Ollama models for dropdown
    fetch(`${API_BASE}/ollama/models`)
      .then(r => r.json())
      .then(data => { if (data.models?.length) setAvailableModels(data.models) })
      .catch(() => {})
  }, [])

  async function handleSave() {
    setSaveMsg('Saving...')
    const payload = {}
    payload.LLM_MODE = llmMode
    if (llmMode === 'local') {
      payload.OLLAMA_BASE_URL = ollamaUrl
      payload.LLM_MODEL = llmModel
    } else {
      payload.API_BASE_URL = apiBaseUrl
      if (apiKey) payload.API_KEY = apiKey
      payload.LLM_MODEL = apiModelName
    }
    payload.EMBED_MODEL = embedModel
    payload.WATCH_DIRS = watchDirs.split('\n').filter(Boolean).join(',')
    payload.SCREENPIPE_URL = screenpipeUrl
    payload.TOP_K = topK
    payload.PINNED_WEIGHT = pinnedWeight
    payload.EMBED_BATCH_INTERVAL = batchInterval
    payload.EMBED_BATCH_SIZE = batchSize
    payload.BACKEND_PORT = backendPort
    payload.LLM_TIMEOUT = llmTimeout

    try {
      const resp = await fetch(`${API_BASE}/settings`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      })
      if (!resp.ok) { setSaveMsg('✗ Save failed'); return }
      const data = await resp.json()
      const msg = data.restart_required ? 'Restart required to apply changes' : 'Saved!'
      setSaveMsg(msg)
      if (!data.restart_required) setTimeout(() => setSaveMsg(''), 3000)
    } catch (e) {
      setSaveMsg('✗ ' + e.message)
    }
  }

  return (
    <div>
      <h1 style={{ fontSize: 24, fontWeight: 700, marginBottom: 24, color: '#1a1a2e' }}>Settings</h1>

      {/* LLM Backend */}
      <div style={card}>
        <h2 style={{ fontSize: 16, fontWeight: 600, marginBottom: 16, color: '#333' }}>LLM Backend</h2>
        <div style={{ display: 'flex', gap: 16, marginBottom: 16 }}>
          {['local', 'api'].map(mode => (
            <label key={mode} style={{ fontSize: 13, cursor: 'pointer', display: 'flex', alignItems: 'center', gap: 6 }}>
              <input type="radio" name="llmMode" value={mode} checked={llmMode === mode} onChange={() => setLlmMode(mode)} />
              {mode === 'local' ? 'Local (Ollama)' : 'API (OpenAI-compatible)'}
            </label>
          ))}
        </div>

        {llmMode === 'local' && (
          <>
            <label style={labelStyle}>Ollama URL</label>
            <input style={{ ...inputStyle, marginBottom: 12 }} value={ollamaUrl} onChange={e => setOllamaUrl(e.target.value)} />
            <label style={labelStyle}>LLM Model</label>
            {availableModels.length > 0 ? (
              <select style={{ ...inputStyle, marginBottom: 4 }} value={llmModel} onChange={e => setLlmModel(e.target.value)}>
                {availableModels.map(m => <option key={m} value={m}>{m}</option>)}
              </select>
            ) : (
              <input style={{ ...inputStyle, marginBottom: 4 }} value={llmModel} onChange={e => setLlmModel(e.target.value)} placeholder="qwen3:8b" />
            )}
            <p style={descStyle}>Model dropdown populated from Ollama. Start Ollama to see available models.</p>
          </>
        )}

        {llmMode === 'api' && (
          <>
            <label style={labelStyle}>Base URL</label>
            <input style={{ ...inputStyle, marginBottom: 12 }} value={apiBaseUrl} onChange={e => setApiBaseUrl(e.target.value)} placeholder="https://api.openai.com/v1" />
            <label style={labelStyle}>API Key</label>
            <input type="password" style={{ ...inputStyle, marginBottom: 12 }} value={apiKey} onChange={e => setApiKey(e.target.value)} placeholder="Leave blank to keep existing key" />
            <label style={labelStyle}>Model Name</label>
            <input style={{ ...inputStyle, marginBottom: 4 }} value={apiModelName} onChange={e => setApiModelName(e.target.value)} placeholder="gpt-4o" />
          </>
        )}

        <label style={{ ...labelStyle, marginTop: 12 }}>LLM Timeout (seconds)</label>
        <input type="number" style={{ ...inputStyle, maxWidth: 120 }} value={llmTimeout} min={5} max={120} onChange={e => setLlmTimeout(Number(e.target.value))} />
      </div>

      {/* Embeddings */}
      <div style={card}>
        <h2 style={{ fontSize: 16, fontWeight: 600, marginBottom: 8, color: '#333' }}>Embeddings</h2>
        <p style={{ fontSize: 13, color: '#555', marginBottom: 12 }}>Always local via BGE-M3 for privacy. No API calls for embeddings.</p>
        <label style={labelStyle}>Embed Model</label>
        <input style={{ ...inputStyle, maxWidth: 240 }} value={embedModel} onChange={e => setEmbedModel(e.target.value)} />
      </div>

      {/* RAG Parameters */}
      <div style={card}>
        <h2 style={{ fontSize: 16, fontWeight: 600, marginBottom: 16, color: '#333' }}>RAG Parameters</h2>
        <label style={labelStyle}>Top K Results</label>
        <input type="number" style={{ ...inputStyle, maxWidth: 120, marginBottom: 12 }} value={topK} min={1} max={20} onChange={e => setTopK(Number(e.target.value))} />
        <label style={labelStyle}>Pinned Memory Weight</label>
        <input type="number" style={{ ...inputStyle, maxWidth: 120 }} value={pinnedWeight} min={1.0} max={3.0} step={0.1} onChange={e => setPinnedWeight(Number(e.target.value))} />
        <p style={descStyle}>Pinned memories get this weight multiplier in retrieval ranking. Range: 1.0–3.0.</p>
      </div>

      {/* File Watching */}
      <div style={card}>
        <h2 style={{ fontSize: 16, fontWeight: 600, marginBottom: 16, color: '#333' }}>File Watching</h2>
        <label style={labelStyle}>Watch Directories (one per line)</label>
        <textarea
          style={{ ...inputStyle, height: 80, resize: 'vertical', fontFamily: 'monospace' }}
          value={watchDirs}
          onChange={e => setWatchDirs(e.target.value)}
          placeholder={'C:\\Users\\YourName\\Desktop\nC:\\Users\\YourName\\Documents'}
        />
        <p style={descStyle}>Clio will monitor these directories for file changes.</p>
        <label style={{ ...labelStyle, marginTop: 12 }}>Screenpipe URL</label>
        <input style={{ ...inputStyle, maxWidth: 280 }} value={screenpipeUrl} onChange={e => setScreenpipeUrl(e.target.value)} />
      </div>

      {/* Advanced */}
      <div style={card}>
        <h2 style={{ fontSize: 16, fontWeight: 600, marginBottom: 16, color: '#333' }}>Advanced</h2>
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 16 }}>
          <div>
            <label style={labelStyle}>Batch Interval (seconds)</label>
            <input type="number" style={inputStyle} value={batchInterval} min={60} max={3600} onChange={e => setBatchInterval(Number(e.target.value))} />
          </div>
          <div>
            <label style={labelStyle}>Batch Size</label>
            <input type="number" style={inputStyle} value={batchSize} min={10} max={500} onChange={e => setBatchSize(Number(e.target.value))} />
          </div>
          <div>
            <label style={labelStyle}>Backend Port</label>
            <input type="number" style={inputStyle} value={backendPort} min={1024} max={65535} onChange={e => setBackendPort(Number(e.target.value))} />
          </div>
        </div>
        <p style={{ ...descStyle, marginTop: 8 }}>Changes to port require backend restart to take effect.</p>
      </div>

      {/* Save */}
      <div style={{ display: 'flex', alignItems: 'center', gap: 16, paddingBottom: 32 }}>
        <button
          onClick={handleSave}
          style={{ background: '#1a1a2e', color: '#fff', border: 'none', borderRadius: 8, padding: '10px 28px', fontSize: 14, cursor: 'pointer', fontWeight: 600 }}
        >
          Save Settings
        </button>
        {saveMsg && (
          <span style={{ fontSize: 13, color: saveMsg.startsWith('✗') ? '#ef4444' : saveMsg.startsWith('Restart') ? '#f59e0b' : '#22c55e', fontWeight: 500 }}>
            {saveMsg}
          </span>
        )}
      </div>
    </div>
  )
}
