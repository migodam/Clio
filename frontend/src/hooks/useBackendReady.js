import { useState, useEffect } from 'react'
import { API_BASE } from '../constants'

/**
 * Poll the backend /status endpoint until it responds OK.
 * Returns { ready: bool, error: string | null }
 */
export function useBackendReady() {
  const [ready, setReady] = useState(false)
  const [error, setError] = useState(null)

  useEffect(() => {
    let cancelled = false
    let attempts = 0
    const MAX_ATTEMPTS = 20  // 10s at 500ms intervals

    const timer = setInterval(async () => {
      attempts++  // count every attempt, regardless of failure type
      if (attempts > MAX_ATTEMPTS) {
        if (!cancelled) {
          setError('Backend failed to start after 10s')
          clearInterval(timer)
        }
        return
      }

      try {
        const r = await fetch(`${API_BASE}/status`)
        if (r.ok) {
          if (!cancelled) {
            setReady(true)
            clearInterval(timer)
          }
          return
        }
      } catch {
        // backend not up yet
      }
    }, 500)

    return () => {
      cancelled = true
      clearInterval(timer)
    }
  }, [])

  return { ready, error }
}
