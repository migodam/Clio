import { useEffect, useMemo, useState } from 'react'
import { invoke } from '@tauri-apps/api/core'
import { API_BASE, persistBackendPort } from '../../constants'
import { fetchJson, requestJson } from '../backendFetch'
import { buildSettingsPayload, DEFAULT_SETTINGS_FORM, settingsToForm } from '../settingsShared'

const card = {
  background: '#fff',
  borderRadius: 12,
  padding: 24,
  boxShadow: '0 1px 4px rgba(0,0,0,0.08)',
  marginBottom: 24,
}

const labelStyle = {
  display: 'block',
  fontSize: 13,
  fontWeight: 600,
  color: '#333',
  marginBottom: 6,
}

const inputStyle = {
  width: '100%',
  fontSize: 13,
  padding: '8px 12px',
  borderRadius: 6,
  border: '1px solid #d1d5db',
  boxSizing: 'border-box',
  outline: 'none',
}

const descStyle = { fontSize: 12, color: '#888', marginTop: 4 }

function modelReady(models, selectedModel) {
  return models.some((item) => item.includes(selectedModel))
}

export default function SettingsPage() {
  const [form, setForm] = useState(DEFAULT_SETTINGS_FORM)
  const [availableModels, setAvailableModels] = useState([])
  const [statusData, setStatusData] = useState(null)
  const [pulling, setPulling] = useState(false)
  const [saving, setSaving] = useState(false)
  const [saveMsg, setSaveMsg] = useState('')

  useEffect(() => {
    async function bootstrap() {
      try {
        const [settingsResp, modelsResp, statusResp] = await Promise.all([
          fetchJson(`${API_BASE}/settings`, 'Failed to load settings'),
          fetchJson(`${API_BASE}/ollama/models`, 'Failed to load Ollama models').catch(() => ({ models: [] })),
          fetchJson(`${API_BASE}/status`, 'Failed to load backend status').catch(() => null),
        ])
        setForm(settingsToForm(settingsResp))
        setAvailableModels(modelsResp.models || [])
        setStatusData(statusResp)
      } catch {
        setSaveMsg('Could not load current settings')
      }
    }

    bootstrap()
  }, [])

  const localModelReady = useMemo(
    () => modelReady(availableModels, form.llmModel),
    [availableModels, form.llmModel],
  )

  async function refreshStatus() {
    try {
      const [statusResp, modelsResp] = await Promise.all([
        fetchJson(`${API_BASE}/status`, 'Failed to load backend status'),
        fetchJson(`${API_BASE}/ollama/models`, 'Failed to load Ollama models').catch(() => ({ models: [] })),
      ])
      setStatusData(statusResp)
      setAvailableModels(modelsResp.models || [])
    } catch {
      setSaveMsg('Could not reach the backend. If a backend error window is open, fix that first and restart Clio.')
    }
  }

  async function pullModel() {
    if (!form.llmModel.trim()) {
      setSaveMsg('Enter a model name first')
      return
    }

    setPulling(true)
    setSaveMsg('')
    try {
      const data = await requestJson(
        `${API_BASE}/ollama/pull`,
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ model: form.llmModel.trim() }),
        },
        'Model pull failed',
      )
      if (!data.success) {
        throw new Error(data.error || 'Model pull failed')
      }
      setSaveMsg(`Downloaded ${data.model}`)
      await refreshStatus()
    } catch (e) {
      setSaveMsg(`Pull failed: ${e.message}`)
    } finally {
      setPulling(false)
    }
  }

  async function addWatchDirectory() {
    try {
      const selected = await invoke('pick_watch_directory')
      if (!selected) return
      setForm((prev) => ({
        ...prev,
        watchDirs: Array.from(new Set([...prev.watchDirs, selected])),
      }))
    } catch (e) {
      setSaveMsg(`Could not open folder picker: ${e}`)
    }
  }

  async function handleSave() {
    setSaving(true)
    setSaveMsg('Saving...')
    const previousPort = statusData?.backend_port ?? DEFAULT_SETTINGS_FORM.backendPort
    const payload = buildSettingsPayload(form)
    persistBackendPort(payload.BACKEND_PORT)

    try {
      const data = await requestJson(
        `${API_BASE}/settings`,
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(payload),
        },
        'Save failed',
      )
      if (!data.success) {
        throw new Error(data.error || 'Save failed')
      }

      if (data.restart_required) {
        try {
          await invoke('stop_backend')
          await invoke('start_backend')
        } catch {
          // Dashboard can still recover the backend manually.
        }
      }

      setSaveMsg(data.restart_required ? 'Saved and restarted backend' : 'Saved')
      await refreshStatus()

      if (payload.BACKEND_PORT !== previousPort) {
        window.location.reload()
      }
    } catch (e) {
      setSaveMsg(`Save failed: ${e.message}`)
    } finally {
      setSaving(false)
    }
  }

  return (
    <div>
      <h1 style={{ fontSize: 24, fontWeight: 700, marginBottom: 24, color: '#1a1a2e' }}>Settings</h1>

      <div style={card}>
        <h2 style={{ fontSize: 16, fontWeight: 600, marginBottom: 16, color: '#333' }}>Runtime</h2>
        <div style={{ display: 'flex', gap: 16, marginBottom: 16 }}>
          {['local', 'api'].map((mode) => (
            <label key={mode} style={{ fontSize: 13, cursor: 'pointer', display: 'flex', alignItems: 'center', gap: 6 }}>
              <input
                type="radio"
                name="llmMode"
                value={mode}
                checked={form.llmMode === mode}
                onChange={() => setForm((prev) => ({ ...prev, llmMode: mode }))}
              />
              {mode === 'local' ? 'Local (Ollama)' : 'API'}
            </label>
          ))}
        </div>

        {form.llmMode === 'local' ? (
          <>
            <label style={labelStyle}>Ollama URL</label>
            <input
              style={{ ...inputStyle, marginBottom: 12 }}
              value={form.ollamaUrl}
              onChange={(e) => setForm((prev) => ({ ...prev, ollamaUrl: e.target.value }))}
            />

            {availableModels.length > 0 && (
              <>
                <label style={labelStyle}>Detected models</label>
                <select
                  style={{ ...inputStyle, marginBottom: 12 }}
                  value={availableModels.includes(form.llmModel) ? form.llmModel : ''}
                  onChange={(e) => setForm((prev) => ({ ...prev, llmModel: e.target.value || prev.llmModel }))}
                >
                  <option value="">Keep custom value</option>
                  {availableModels.map((model) => (
                    <option key={model} value={model}>{model}</option>
                  ))}
                </select>
              </>
            )}

            <label style={labelStyle}>Model name</label>
            <input
              style={{ ...inputStyle, marginBottom: 4 }}
              value={form.llmModel}
              onChange={(e) => setForm((prev) => ({ ...prev, llmModel: e.target.value }))}
              placeholder="llama3.1:8b, qwen2.5:14b, ..."
            />
            <p style={descStyle}>You can select an installed model or enter any Ollama model name manually.</p>

            <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginTop: 12 }}>
              <button onClick={pullModel} style={{ background: '#f1f5f9', border: '1px solid #d1d5db', borderRadius: 8, padding: '8px 16px', cursor: 'pointer', fontWeight: 600 }} disabled={pulling}>
                {pulling ? 'Downloading...' : 'Download Model'}
              </button>
              <span style={{ fontSize: 12, color: localModelReady ? '#22c55e' : '#666' }}>
                {localModelReady ? 'Selected model is installed.' : 'Selected model is not installed yet.'}
              </span>
            </div>
          </>
        ) : (
          <>
            <label style={labelStyle}>API Base URL</label>
            <input
              style={{ ...inputStyle, marginBottom: 12 }}
              value={form.apiBaseUrl}
              onChange={(e) => setForm((prev) => ({ ...prev, apiBaseUrl: e.target.value }))}
              placeholder="https://api.openai.com/v1"
            />

            <label style={labelStyle}>API Key</label>
            <input
              type="password"
              style={{ ...inputStyle, marginBottom: 12 }}
              value={form.apiKey}
              onChange={(e) => setForm((prev) => ({ ...prev, apiKey: e.target.value }))}
              placeholder={form.apiKeySet ? 'Stored key will be kept if left blank' : 'Enter API key'}
            />

            <label style={labelStyle}>Model name</label>
            <input
              style={{ ...inputStyle, marginBottom: 4 }}
              value={form.llmModel}
              onChange={(e) => setForm((prev) => ({ ...prev, llmModel: e.target.value }))}
              placeholder="gpt-4o-mini, claude-sonnet, ..."
            />
            <p style={descStyle}>Any OpenAI-compatible base URL and model name are supported.</p>
          </>
        )}
      </div>

      <div style={card}>
        <h2 style={{ fontSize: 16, fontWeight: 600, marginBottom: 8, color: '#333' }}>Health</h2>
        <p style={{ fontSize: 13, color: '#555', marginBottom: 12 }}>
          Ollama: {statusData?.capabilities?.ollama_available ? 'ready' : 'not ready'} | ScreenPipe: {statusData?.capabilities?.screenpipe_available ? 'available' : 'optional / unavailable'}
        </p>
        <p style={{ fontSize: 13, color: '#555', marginBottom: 12 }}>
          Embeddings stay local by default using {form.embedModel}.
        </p>
        <button
          onClick={refreshStatus}
          style={{ background: '#f1f5f9', border: '1px solid #d1d5db', borderRadius: 8, padding: '8px 16px', cursor: 'pointer', fontWeight: 600 }}
        >
          Refresh Checks
        </button>
      </div>

      <div style={card}>
        <h2 style={{ fontSize: 16, fontWeight: 600, marginBottom: 16, color: '#333' }}>Collection</h2>
        <div style={{ display: 'flex', gap: 12, marginBottom: 12 }}>
          <button
            onClick={addWatchDirectory}
            style={{ background: '#f1f5f9', border: '1px solid #d1d5db', borderRadius: 8, padding: '8px 16px', cursor: 'pointer', fontWeight: 600 }}
          >
            Add Watch Folder
          </button>
        </div>

        <div style={{ border: '1px solid #e2e8f0', borderRadius: 8, minHeight: 100, padding: 12, marginBottom: 16 }}>
          {form.watchDirs.length === 0 ? (
            <div style={{ fontSize: 13, color: '#888' }}>No watch folders selected.</div>
          ) : (
            form.watchDirs.map((dir) => (
              <div key={dir} style={{ display: 'flex', justifyContent: 'space-between', gap: 12, marginBottom: 8, fontSize: 13 }}>
                <span style={{ color: '#333', wordBreak: 'break-all' }}>{dir}</span>
                <button
                  onClick={() => setForm((prev) => ({ ...prev, watchDirs: prev.watchDirs.filter((item) => item !== dir) }))}
                  style={{ background: 'none', border: 'none', color: '#ef4444', cursor: 'pointer' }}
                >
                  Remove
                </button>
              </div>
            ))
          )}
        </div>

        <label style={labelStyle}>ScreenPipe URL</label>
        <input
          style={{ ...inputStyle, maxWidth: 320 }}
          value={form.screenpipeUrl}
          onChange={(e) => setForm((prev) => ({ ...prev, screenpipeUrl: e.target.value }))}
        />
        <p style={descStyle}>Optional. Clio works without ScreenPipe, but OCR memories will be unavailable.</p>
      </div>

      <div style={card}>
        <h2 style={{ fontSize: 16, fontWeight: 600, marginBottom: 16, color: '#333' }}>Advanced</h2>
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 16 }}>
          <div>
            <label style={labelStyle}>Embedding model</label>
            <input
              style={inputStyle}
              value={form.embedModel}
              onChange={(e) => setForm((prev) => ({ ...prev, embedModel: e.target.value }))}
            />
          </div>
          <div>
            <label style={labelStyle}>LLM timeout (seconds)</label>
            <input
              type="number"
              style={inputStyle}
              value={form.llmTimeout}
              min={5}
              max={300}
              onChange={(e) => setForm((prev) => ({ ...prev, llmTimeout: Number(e.target.value) }))}
            />
          </div>
          <div>
            <label style={labelStyle}>Top K</label>
            <input
              type="number"
              style={inputStyle}
              value={form.topK}
              min={1}
              max={20}
              onChange={(e) => setForm((prev) => ({ ...prev, topK: Number(e.target.value) }))}
            />
          </div>
          <div>
            <label style={labelStyle}>Pinned weight</label>
            <input
              type="number"
              style={inputStyle}
              value={form.pinnedWeight}
              min={1}
              max={5}
              step={0.1}
              onChange={(e) => setForm((prev) => ({ ...prev, pinnedWeight: Number(e.target.value) }))}
            />
          </div>
          <div>
            <label style={labelStyle}>Batch interval (seconds)</label>
            <input
              type="number"
              style={inputStyle}
              value={form.batchInterval}
              min={30}
              max={3600}
              onChange={(e) => setForm((prev) => ({ ...prev, batchInterval: Number(e.target.value) }))}
            />
          </div>
          <div>
            <label style={labelStyle}>Batch size</label>
            <input
              type="number"
              style={inputStyle}
              value={form.batchSize}
              min={10}
              max={500}
              onChange={(e) => setForm((prev) => ({ ...prev, batchSize: Number(e.target.value) }))}
            />
          </div>
          <div>
            <label style={labelStyle}>Backend port</label>
            <input
              type="number"
              style={inputStyle}
              value={form.backendPort}
              min={1024}
              max={65535}
              onChange={(e) => setForm((prev) => ({ ...prev, backendPort: Number(e.target.value) }))}
            />
          </div>
        </div>
      </div>

      <div style={{ display: 'flex', alignItems: 'center', gap: 16, paddingBottom: 32 }}>
        <button
          onClick={handleSave}
          disabled={saving}
          style={{ background: '#1a1a2e', color: '#fff', border: 'none', borderRadius: 8, padding: '10px 28px', fontSize: 14, cursor: 'pointer', fontWeight: 600, opacity: saving ? 0.7 : 1 }}
        >
          {saving ? 'Saving...' : 'Save Settings'}
        </button>
        {saveMsg && (
          <span style={{ fontSize: 13, color: saveMsg.toLowerCase().includes('failed') ? '#ef4444' : '#22c55e', fontWeight: 500 }}>
            {saveMsg}
          </span>
        )}
      </div>
    </div>
  )
}
