export const DEFAULT_SETTINGS_FORM = {
  llmMode: 'local',
  ollamaUrl: 'http://localhost:11434',
  llmModel: 'qwen3:8b',
  apiBaseUrl: '',
  apiKey: '',
  apiKeySet: false,
  embedModel: 'bge-m3',
  watchDirs: [],
  screenpipeUrl: 'http://localhost:3030',
  topK: 5,
  pinnedWeight: 1.5,
  batchInterval: 300,
  batchSize: 50,
  backendPort: 8765,
  llmTimeout: 30,
}

export function splitWatchDirs(value = '') {
  return value
    .split(',')
    .map((item) => item.trim())
    .filter(Boolean)
}

export function joinWatchDirs(items = []) {
  return items
    .map((item) => item.trim())
    .filter(Boolean)
    .join(',')
}

export function settingsToForm(data = {}) {
  return {
    ...DEFAULT_SETTINGS_FORM,
    llmMode: data.LLM_MODE || DEFAULT_SETTINGS_FORM.llmMode,
    ollamaUrl: data.OLLAMA_BASE_URL || DEFAULT_SETTINGS_FORM.ollamaUrl,
    llmModel: data.LLM_MODEL || DEFAULT_SETTINGS_FORM.llmModel,
    apiBaseUrl: data.API_BASE_URL || DEFAULT_SETTINGS_FORM.apiBaseUrl,
    apiKeySet: Boolean(data.API_KEY_SET),
    embedModel: data.EMBED_MODEL || DEFAULT_SETTINGS_FORM.embedModel,
    watchDirs: splitWatchDirs(data.WATCH_DIRS || ''),
    screenpipeUrl: data.SCREENPIPE_URL || DEFAULT_SETTINGS_FORM.screenpipeUrl,
    topK: Number(data.TOP_K ?? DEFAULT_SETTINGS_FORM.topK),
    pinnedWeight: Number(data.PINNED_WEIGHT ?? DEFAULT_SETTINGS_FORM.pinnedWeight),
    batchInterval: Number(data.EMBED_BATCH_INTERVAL ?? DEFAULT_SETTINGS_FORM.batchInterval),
    batchSize: Number(data.EMBED_BATCH_SIZE ?? DEFAULT_SETTINGS_FORM.batchSize),
    backendPort: Number(data.BACKEND_PORT ?? DEFAULT_SETTINGS_FORM.backendPort),
    llmTimeout: Number(data.LLM_TIMEOUT ?? DEFAULT_SETTINGS_FORM.llmTimeout),
    apiKey: '',
  }
}

export function buildSettingsPayload(form) {
  const payload = {
    LLM_MODE: form.llmMode,
    LLM_MODEL: form.llmModel.trim(),
    EMBED_MODEL: form.embedModel.trim(),
    WATCH_DIRS: joinWatchDirs(form.watchDirs),
    SCREENPIPE_URL: form.screenpipeUrl.trim(),
    TOP_K: Number(form.topK),
    PINNED_WEIGHT: Number(form.pinnedWeight),
    EMBED_BATCH_INTERVAL: Number(form.batchInterval),
    EMBED_BATCH_SIZE: Number(form.batchSize),
    BACKEND_PORT: Number(form.backendPort),
    LLM_TIMEOUT: Number(form.llmTimeout),
  }

  if (form.llmMode === 'local') {
    payload.OLLAMA_BASE_URL = form.ollamaUrl.trim()
  } else {
    payload.API_BASE_URL = form.apiBaseUrl.trim()
    if (form.apiKey.trim()) {
      payload.API_KEY = form.apiKey.trim()
    }
  }

  return payload
}
