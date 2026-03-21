import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { API_BASE } from '../../constants'

const card = { background: '#fff', borderRadius: 16, padding: 40, width: 480, boxShadow: '0 8px 32px rgba(0,0,0,0.12)' }
const btn = { padding: '10px 24px', borderRadius: 8, fontSize: 14, cursor: 'pointer', border: 'none', fontWeight: 600 }
const primaryBtn = { ...btn, background: '#1a1a2e', color: '#fff' }
const secondaryBtn = { ...btn, background: '#f1f5f9', color: '#333', border: '1px solid #d1d5db', cursor: 'pointer' }
const inputStyle = { width: '100%', fontSize: 13, padding: '8px 12px', borderRadius: 6, border: '1px solid #d1d5db', boxSizing: 'border-box' }

export default function OnboardingWizard() {
  const navigate = useNavigate()
  const [step, setStep] = useState(1)

  // Step 1 state
  const [connStatus, setConnStatus] = useState(null)  // null | 'checking' | 'ok' | 'error'
  const [connError, setConnError] = useState('')
  const [connModel, setConnModel] = useState('')

  // Step 2 state
  const [models, setModels] = useState([])
  const [selectedModel, setSelectedModel] = useState('qwen3:8b')
  const [modelSaved, setModelSaved] = useState(false)
  const [modelError, setModelError] = useState('')

  // Step 3 state
  const [watchDirs, setWatchDirs] = useState('')
  const [finishing, setFinishing] = useState(false)
  const [finishError, setFinishError] = useState('')

  async function checkOllama() {
    setConnStatus('checking')
    setConnError('')
    try {
      const r = await fetch(`${API_BASE}/status`)
      const data = await r.json()
      if (data.llm?.ok) {
        setConnStatus('ok')
        setConnModel(data.llm.llm_model || '')
      } else {
        setConnStatus('error')
        setConnError(data.llm?.error || 'LLM not ready')
      }
    } catch (e) {
      setConnStatus('error')
      setConnError('Cannot reach backend: ' + e.message)
    }
  }

  async function goToStep2() {
    // Fetch available models
    try {
      const r = await fetch(`${API_BASE}/ollama/models`)
      const data = await r.json()
      if (data.models?.length) {
        setModels(data.models)
        // Pre-select qwen3:8b if present, else first model
        const preferred = data.models.find(m => m.includes('qwen3'))
        setSelectedModel(preferred || data.models[0])
      }
    } catch (_) {}
    setStep(2)
  }

  async function applyModel() {
    setModelError('')
    try {
      const resp = await fetch(`${API_BASE}/settings`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ LLM_MODEL: selectedModel }),
      })
      if (!resp.ok) throw new Error('HTTP ' + resp.status)
      setModelSaved(true)
      setStep(3)
    } catch (e) {
      setModelError('Failed to save model. Please try again.')
    }
  }

  async function finish(skipDirs) {
    setFinishing(true)
    setFinishError('')
    try {
      if (!skipDirs && watchDirs.trim()) {
        const resp = await fetch(`${API_BASE}/settings`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ WATCH_DIRS: watchDirs.split('\n').filter(Boolean).map(s => s.trim()).join(',') }),
        })
        if (!resp.ok) throw new Error('HTTP ' + resp.status)
      }
      localStorage.setItem('clio_onboarded', 'true')
      navigate('/control')
    } catch (e) {
      setFinishError('Failed to save directories. Please try again or click Skip.')
      setFinishing(false)
    }
  }

  return (
    <div style={card}>
      {/* Step indicator */}
      <div style={{ display: 'flex', gap: 8, marginBottom: 32 }}>
        {[1,2,3].map(s => (
          <div key={s} style={{ flex: 1, height: 4, borderRadius: 2, background: s <= step ? '#1a1a2e' : '#e2e8f0' }} />
        ))}
      </div>

      {step === 1 && (
        <div>
          <h2 style={{ fontSize: 22, fontWeight: 700, marginBottom: 8, color: '#1a1a2e' }}>Welcome to Clio</h2>
          <p style={{ fontSize: 14, color: '#555', marginBottom: 24 }}>
            Let's set up your desktop companion. First, let's check your Ollama connection.
          </p>
          <button onClick={checkOllama} style={{ ...primaryBtn, marginBottom: 16 }} disabled={connStatus === 'checking'}>
            {connStatus === 'checking' ? 'Checking...' : 'Check Connection'}
          </button>
          {connStatus === 'ok' && (
            <div style={{ background: '#f0fdf4', border: '1px solid #bbf7d0', borderRadius: 8, padding: 12, marginBottom: 16 }}>
              <p style={{ color: '#166534', fontSize: 13, margin: 0 }}>
                Connected! Model: <strong>{connModel || 'detected'}</strong>
              </p>
            </div>
          )}
          {connStatus === 'error' && (
            <div style={{ background: '#fef2f2', border: '1px solid #fecaca', borderRadius: 8, padding: 12, marginBottom: 16 }}>
              <p style={{ color: '#dc2626', fontSize: 13, margin: 0 }}>Not connected: {connError}</p>
              <p style={{ color: '#991b1b', fontSize: 12, marginTop: 8 }}>
                Install Ollama from ollama.ai, then run <code>ollama serve</code> and <code>ollama pull qwen3:8b</code>.
              </p>
            </div>
          )}
          <div style={{ display: 'flex', justifyContent: 'flex-end' }}>
            <button
              onClick={goToStep2}
              disabled={connStatus !== 'ok'}
              style={{ ...primaryBtn, opacity: connStatus !== 'ok' ? 0.5 : 1, cursor: connStatus !== 'ok' ? 'default' : 'pointer' }}
            >
              Continue →
            </button>
          </div>
        </div>
      )}

      {step === 2 && (
        <div>
          <h2 style={{ fontSize: 22, fontWeight: 700, marginBottom: 8, color: '#1a1a2e' }}>Select Model</h2>
          <p style={{ fontSize: 14, color: '#555', marginBottom: 24 }}>Choose your LLM model.</p>
          <label style={{ display: 'block', fontSize: 13, fontWeight: 600, marginBottom: 6, color: '#333' }}>LLM Model</label>
          {models.length > 0 ? (
            <select style={{ ...inputStyle, marginBottom: 8 }} value={selectedModel} onChange={e => setSelectedModel(e.target.value)}>
              {models.map(m => <option key={m} value={m}>{m}</option>)}
            </select>
          ) : (
            <input style={{ ...inputStyle, marginBottom: 8 }} value={selectedModel} onChange={e => setSelectedModel(e.target.value)} placeholder="qwen3:8b" />
          )}
          <p style={{ fontSize: 12, color: '#888', marginBottom: 24 }}>
            Embedding: BGE-M3 (always local, for privacy)
          </p>
          {modelError && <p style={{ color: '#ef4444', fontSize: 12, marginTop: 8 }}>{modelError}</p>}
          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 10 }}>
            <button onClick={() => setStep(1)} style={secondaryBtn}>Back</button>
            <button onClick={applyModel} style={primaryBtn}>Apply →</button>
          </div>
        </div>
      )}

      {step === 3 && (
        <div>
          <h2 style={{ fontSize: 22, fontWeight: 700, marginBottom: 8, color: '#1a1a2e' }}>Watch Directories</h2>
          <p style={{ fontSize: 14, color: '#555', marginBottom: 16 }}>
            Optionally tell Clio which folders to monitor for file changes.
          </p>
          <textarea
            style={{ ...inputStyle, height: 100, resize: 'vertical', fontFamily: 'monospace', marginBottom: 8 }}
            value={watchDirs}
            onChange={e => setWatchDirs(e.target.value)}
            placeholder={'C:\\Users\\YourName\\Desktop\nC:\\Users\\YourName\\Documents'}
          />
          <p style={{ fontSize: 12, color: '#888', marginBottom: 24 }}>One directory per line. You can change this later in Settings.</p>
          {finishError && <p style={{ color: '#ef4444', fontSize: 12, marginTop: 8 }}>{finishError}</p>}
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <button onClick={() => finish(true)} style={secondaryBtn} disabled={finishing}>Skip</button>
            <div style={{ display: 'flex', gap: 10 }}>
              <button onClick={() => setStep(2)} style={secondaryBtn}>Back</button>
              <button onClick={() => finish(false)} style={primaryBtn} disabled={finishing}>
                {finishing ? 'Finishing...' : 'Finish'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
