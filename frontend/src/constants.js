// Backend API base URL — driven by env var VITE_BACKEND_URL if set
export const API_BASE = import.meta.env.VITE_BACKEND_URL || 'http://localhost:8765'
