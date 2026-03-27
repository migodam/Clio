const DEFAULT_BACKEND_PORT = '8765'

export function getStoredBackendPort() {
  return (
    window.localStorage.getItem('clio_backend_port') ||
    import.meta.env.VITE_BACKEND_PORT ||
    DEFAULT_BACKEND_PORT
  )
}

export function persistBackendPort(port) {
  if (!port) return
  window.localStorage.setItem('clio_backend_port', String(port))
}

export const API_BASE =
  import.meta.env.VITE_BACKEND_URL || `http://localhost:${getStoredBackendPort()}`
