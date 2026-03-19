import { useState, useRef } from 'react'

const API_BASE = 'http://localhost:8765'

function ChatBubble() {
  const [query, setQuery] = useState('')
  const [response, setResponse] = useState('')
  const [loading, setLoading] = useState(false)
  const abortRef = useRef(null)

  const send = async () => {
    if (!query.trim() || loading) return
    setLoading(true)
    setResponse('')

    // Cancel any in-flight request
    if (abortRef.current) abortRef.current.abort()
    abortRef.current = new AbortController()

    try {
      const res = await fetch(`${API_BASE}/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query, stream: true }),
        signal: abortRef.current.signal,
      })

      const reader = res.body.getReader()
      const decoder = new TextDecoder()
      let buffer = ''

      while (true) {
        const { done, value } = await reader.read()
        if (done) break

        buffer += decoder.decode(value, { stream: true })
        const lines = buffer.split('\n')
        buffer = lines.pop() // keep incomplete line

        for (const line of lines) {
          if (!line.startsWith('data: ')) continue
          const raw = line.slice(6).trim()
          if (raw === '[DONE]') break
          try {
            const { chunk } = JSON.parse(raw)
            if (chunk) setResponse(prev => prev + chunk)
          } catch {
            // ignore malformed lines
          }
        }
      }
    } catch (err) {
      if (err.name !== 'AbortError') {
        setResponse(`Error: ${err.message}`)
      }
    } finally {
      setLoading(false)
    }
  }

  const handleKey = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      send()
    }
  }

  return (
    <div style={{ width: '100%', padding: '4px', boxSizing: 'border-box' }}>
      {response && (
        <div style={{
          background: 'rgba(255,255,255,0.9)',
          borderRadius: 8,
          padding: '6px 8px',
          marginBottom: 4,
          fontSize: 12,
          maxHeight: 80,
          overflowY: 'auto',
          whiteSpace: 'pre-wrap',
        }}>
          {response}
        </div>
      )}
      <div style={{ display: 'flex', gap: 4 }}>
        <input
          value={query}
          onChange={e => setQuery(e.target.value)}
          onKeyDown={handleKey}
          placeholder="Ask Clio..."
          disabled={loading}
          style={{ flex: 1, fontSize: 11, padding: '2px 6px', borderRadius: 4, border: '1px solid #ccc' }}
        />
        <button
          onClick={send}
          disabled={loading || !query.trim()}
          style={{ fontSize: 11, padding: '2px 8px', borderRadius: 4 }}
        >
          {loading ? '…' : '→'}
        </button>
      </div>
    </div>
  )
}

export default ChatBubble
