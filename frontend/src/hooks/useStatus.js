import { useState, useEffect, useCallback } from 'react'
import { API_BASE } from '../constants'
import { fetchJson } from '../control/backendFetch'

export function useStatus(intervalMs = 10000) {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  const refetch = useCallback(async () => {
    try {
      const payload = await fetchJson(`${API_BASE}/status`, 'Status request failed', { timeoutMs: 2500 })
      setData(payload)
      setError(null)
    } catch (e) {
      setData(null)
      setError(e.message || String(e))
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    refetch()
    const id = setInterval(refetch, intervalMs)
    return () => clearInterval(id)
  }, [refetch, intervalMs])

  return { data, loading, error, refetch }
}
