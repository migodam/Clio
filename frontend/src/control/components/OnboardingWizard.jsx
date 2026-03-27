import { useEffect, useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { invoke } from '@tauri-apps/api/core'
import { API_BASE, persistBackendPort } from '../../constants'
import { fetchJson, requestJson } from '../backendFetch'
import { buildSettingsPayload, DEFAULT_SETTINGS_FORM, settingsToForm } from '../settingsShared'

const card = {
  background: '#fff',
  borderRadius: 16,
  padding: 40,
  width: 560,
  boxShadow: '0 8px 32px rgba(0,0,0,0.12)',
}

const btn = {
  padding: '10px 24px',
  borderRadius: 8,
  fontSize: 14,
  cursor: 'pointer',
  border: 'none',
  fontWeight: 600,
}

const primaryBtn = { ...btn, background: '#1a1a2e', color: '#fff' }
const secondaryBtn = { ...btn, background: '#f1f5f9', color: '#333', border: '1px solid #d1d5db' }
const inputStyle = {
  width: '100%',
  fontSize: 13,
  padding: '8px 12px',
  borderRadius: 6,
  border: '1px solid #d1d5db',
  boxSizing: 'border-box',
}

function modelReady(models, selectedModel) {
  return models.some((item) => item.includes(selectedModel))
}

export default function OnboardingWizard() {
  const navigate = useNavigate()
  const [step, setStep] = useState(1)
  const [form, setForm] = useState(DEFAULT_SETTINGS_FORM)
  const [availableModels, setAvailableModels] = useState([])
  const [statusData, setStatusData] = useState(null)
  const [checking, setChecking] = useState(false)
  const [pulling, setPulling] = useState(false)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    async function bootstrap() {
      try {
        const [settingsResp, modelsResp, statusResp] = await Promise.all([
          fetchJson(`${API_BASE}/settings`, 'Failed to load settings'),
          fetchJson(`${API_BASE}/ollama/models`, 'Failed to load Ollama models').catch(() => ({ models: [] })),
          fetchJson(`${API_BASE}/status`, 'Failed to load backend status').catch(() => null),
        ])
        setForm((prev) => ({ ...prev, ...settingsToForm(settingsResp) }))
        setAvailableModels(modelsResp.models || [])
        setStatusData(statusResp)
      } catch {
        // Keep defaults for first-run environments.
      }
    }

    bootstrap()
  }, [])

  const localModelReady = useMemo(
    () => modelReady(availableModels, form.llmModel),
    [availableModels, form.llmModel],
  )

  const apiInputsValid = Boolean(
    form.apiBaseUrl.trim() &&
      (form.apiKey.trim() || form.apiKeySet) &&
      form.llmModel.trim(),
  )

  const canContinueDependencies =
    form.llmMode === 'local'
      ? Boolean(statusData?.capabilities?.ollama_available)
      : apiInputsValid

  async function refreshChecks() {
    setChecking(true)
    setError('')
    try {
      const [statusResp, modelsResp] = await Promise.all([
        fetchJson(`${API_BASE}/status`, 'Failed to load backend status'),
        fetchJson(`${API_BASE}/ollama/models`, 'Failed to load Ollama models').catch(() => ({ models: [] })),
      ])
      setStatusData(statusResp)
      setAvailableModels(modelsResp.models || [])
    } catch (e) {
      setError(`Dependency check failed: ${e.message}`)
    } finally {
      setChecking(false)
    }
  }

  async function pullModel() {
    if (!form.llmModel.trim()) {
      setError('Please enter a model name first.')
      return
    }

    setPulling(true)
    setError('')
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
      await refreshChecks()
    } catch (e) {
      setError(`Pull failed: ${e.message}`)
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
      setError(`Could not open folder picker: ${e}`)
    }
  }

  async function finishSetup() {
    setSaving(true)
    setError('')
    try {
      const previousPort = statusData?.backend_port ?? DEFAULT_SETTINGS_FORM.backendPort
      const payload = buildSettingsPayload(form)
      persistBackendPort(payload.BACKEND_PORT)
      const data = await requestJson(
        `${API_BASE}/settings`,
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(payload),
        },
        'Failed to save settings',
      )
      if (!data.success) {
        throw new Error(data.error || 'Failed to save settings')
      }

      if (data.restart_required) {
        try {
          await invoke('stop_backend')
          await invoke('start_backend')
        } catch {
          // Continue; backend controls remain available from the dashboard.
        }
      }

      localStorage.setItem('clio_onboarded', 'true')
      navigate('/control')
      if (payload.BACKEND_PORT !== previousPort) {
        window.location.reload()
      }
    } catch (e) {
      setError(e.message)
      setSaving(false)
      return
    }

    setSaving(false)
  }

  return (
    <div style={card}>
      <div style={{ display: 'flex', gap: 8, marginBottom: 32 }}>
        {[1, 2, 3, 4].map((index) => (
          <div
            key={index}
            style={{
              flex: 1,
              height: 4,
              borderRadius: 2,
              background: index <= step ? '#1a1a2e' : '#e2e8f0',
            }}
          />
        ))}
      </div>

      {step === 1 && (
        <div>
          <h2 style={{ fontSize: 22, fontWeight: 700, marginBottom: 8, color: '#1a1a2e' }}>Choose your runtime</h2>
          <p style={{ fontSize: 14, color: '#555', marginBottom: 24 }}>
            Clio is local-first, but you can use either Ollama or any OpenAI-compatible API.
          </p>
          <div style={{ display: 'flex', gap: 16, marginBottom: 24 }}>
            {['local', 'api'].map((mode) => (
              <label
                key={mode}
                style={{
                  flex: 1,
                  display: 'flex',
                  gap: 8,
                  border: '1px solid #d1d5db',
                  borderRadius: 12,
                  padding: 16,
                  cursor: 'pointer',
                  alignItems: 'flex-start',
                }}
              >
                <input
                  type="radio"
                  checked={form.llmMode === mode}
                  onChange={() => setForm((prev) => ({ ...prev, llmMode: mode }))}
                />
                <div>
                  <div style={{ fontSize: 15, fontWeight: 600, color: '#1a1a2e', marginBottom: 4 }}>
                    {mode === 'local' ? 'Local (Ollama)' : 'API'}
                  </div>
                  <div style={{ fontSize: 12, color: '#666' }}>
                    {mode === 'local'
                      ? 'Run your model locally and keep embeddings local.'
                      : 'Use an OpenAI-compatible endpoint with your own model name.'}
                  </div>
                </div>
              </label>
            ))}
          </div>
          <div style={{ display: 'flex', justifyContent: 'flex-end' }}>
            <button onClick={() => setStep(2)} style={primaryBtn}>
              Continue
            </button>
          </div>
        </div>
      )}

      {step === 2 && (
        <div>
          <h2 style={{ fontSize: 22, fontWeight: 700, marginBottom: 8, color: '#1a1a2e' }}>Dependency check</h2>
          <p style={{ fontSize: 14, color: '#555', marginBottom: 20 }}>
            Check the services needed for your selected mode. ScreenPipe is optional.
          </p>

          {form.llmMode === 'local' ? (
            <div style={{ marginBottom: 20 }}>
              <label style={{ display: 'block', fontSize: 13, fontWeight: 600, marginBottom: 6 }}>Ollama URL</label>
              <input
                style={inputStyle}
                value={form.ollamaUrl}
                onChange={(e) => setForm((prev) => ({ ...prev, ollamaUrl: e.target.value }))}
              />
            </div>
          ) : (
            <div style={{ display: 'grid', gap: 12, marginBottom: 20 }}>
              <div>
                <label style={{ display: 'block', fontSize: 13, fontWeight: 600, marginBottom: 6 }}>API Base URL</label>
                <input
                  style={inputStyle}
                  value={form.apiBaseUrl}
                  onChange={(e) => setForm((prev) => ({ ...prev, apiBaseUrl: e.target.value }))}
                  placeholder="https://api.openai.com/v1"
                />
              </div>
              <div>
                <label style={{ display: 'block', fontSize: 13, fontWeight: 600, marginBottom: 6 }}>API Key</label>
                <input
                  type="password"
                  style={inputStyle}
                  value={form.apiKey}
                  onChange={(e) => setForm((prev) => ({ ...prev, apiKey: e.target.value }))}
                  placeholder={form.apiKeySet ? 'Stored key will be kept if left blank' : 'Enter API key'}
                />
              </div>
            </div>
          )}

          <button onClick={refreshChecks} style={{ ...primaryBtn, marginBottom: 16 }} disabled={checking}>
            {checking ? 'Checking...' : 'Run checks'}
          </button>

          <div style={{ display: 'grid', gap: 8, marginBottom: 20 }}>
            {form.llmMode === 'local' ? (
              <div style={{ fontSize: 13, color: '#333' }}>
                Ollama: <strong>{statusData?.capabilities?.ollama_available ? 'reachable' : 'not ready'}</strong>
              </div>
            ) : (
              <div style={{ fontSize: 13, color: '#333' }}>
                API configuration: <strong>{apiInputsValid ? 'complete' : 'incomplete'}</strong>
              </div>
            )}
            <div style={{ fontSize: 13, color: '#333' }}>
              ScreenPipe: <strong>{statusData?.capabilities?.screenpipe_available ? 'available' : 'optional / unavailable'}</strong>
            </div>
            <div style={{ fontSize: 13, color: '#333' }}>
              Embeddings: <strong>{statusData?.capabilities?.embed_model_ready ? 'ready' : 'not ready'}</strong>
            </div>
          </div>

          {error && <p style={{ color: '#ef4444', fontSize: 12, marginBottom: 12 }}>{error}</p>}

          <div style={{ display: 'flex', justifyContent: 'space-between' }}>
            <button onClick={() => setStep(1)} style={secondaryBtn}>Back</button>
            <button
              onClick={() => setStep(3)}
              style={primaryBtn}
              disabled={!canContinueDependencies}
            >
              Continue
            </button>
          </div>
        </div>
      )}

      {step === 3 && (
        <div>
          <h2 style={{ fontSize: 22, fontWeight: 700, marginBottom: 8, color: '#1a1a2e' }}>Model selection</h2>
          <p style={{ fontSize: 14, color: '#555', marginBottom: 20 }}>
            Choose any model you want to use. Clio does not force an 8B model.
          </p>

          {form.llmMode === 'local' && availableModels.length > 0 && (
            <div style={{ marginBottom: 12 }}>
              <label style={{ display: 'block', fontSize: 13, fontWeight: 600, marginBottom: 6 }}>Detected Ollama models</label>
              <select
                style={{ ...inputStyle, marginBottom: 8 }}
                value={availableModels.includes(form.llmModel) ? form.llmModel : ''}
                onChange={(e) => setForm((prev) => ({ ...prev, llmModel: e.target.value || prev.llmModel }))}
              >
                <option value="">Keep custom value</option>
                {availableModels.map((model) => (
                  <option key={model} value={model}>{model}</option>
                ))}
              </select>
            </div>
          )}

          <label style={{ display: 'block', fontSize: 13, fontWeight: 600, marginBottom: 6 }}>
            {form.llmMode === 'local' ? 'Local model name' : 'API model name'}
          </label>
          <input
            style={{ ...inputStyle, marginBottom: 12 }}
            value={form.llmModel}
            onChange={(e) => setForm((prev) => ({ ...prev, llmModel: e.target.value }))}
            placeholder={form.llmMode === 'local' ? 'llama3.1:8b, qwen2.5:14b, ...' : 'gpt-4o-mini, claude-sonnet, ...'}
          />

          {form.llmMode === 'local' && (
            <div style={{ marginBottom: 16 }}>
              <div style={{ fontSize: 13, color: '#333', marginBottom: 8 }}>
                Selected model status: <strong>{localModelReady ? 'installed' : 'not installed yet'}</strong>
              </div>
              {!localModelReady && (
                <button onClick={pullModel} style={secondaryBtn} disabled={pulling}>
                  {pulling ? 'Downloading...' : 'Download model with Ollama'}
                </button>
              )}
            </div>
          )}

          {error && <p style={{ color: '#ef4444', fontSize: 12, marginBottom: 12 }}>{error}</p>}

          <div style={{ display: 'flex', justifyContent: 'space-between' }}>
            <button onClick={() => setStep(2)} style={secondaryBtn}>Back</button>
            <button
              onClick={() => setStep(4)}
              style={primaryBtn}
              disabled={!form.llmModel.trim() || (form.llmMode === 'local' && !localModelReady)}
            >
              Continue
            </button>
          </div>
        </div>
      )}

      {step === 4 && (
        <div>
          <h2 style={{ fontSize: 22, fontWeight: 700, marginBottom: 8, color: '#1a1a2e' }}>Collection setup</h2>
          <p style={{ fontSize: 14, color: '#555', marginBottom: 20 }}>
            Choose folders to watch for file activity. You can skip this and add them later.
          </p>

          <div style={{ display: 'flex', gap: 12, marginBottom: 16 }}>
            <button onClick={addWatchDirectory} style={secondaryBtn}>Add Folder</button>
          </div>

          <div style={{ border: '1px solid #e2e8f0', borderRadius: 8, minHeight: 100, padding: 12, marginBottom: 16 }}>
            {form.watchDirs.length === 0 ? (
              <div style={{ fontSize: 13, color: '#888' }}>No folders selected yet.</div>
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

          {error && <p style={{ color: '#ef4444', fontSize: 12, marginBottom: 12 }}>{error}</p>}

          <div style={{ display: 'flex', justifyContent: 'space-between' }}>
            <button onClick={() => setStep(3)} style={secondaryBtn}>Back</button>
            <button onClick={finishSetup} style={primaryBtn} disabled={saving}>
              {saving ? 'Saving...' : 'Finish'}
            </button>
          </div>
        </div>
      )}
    </div>
  )
}
