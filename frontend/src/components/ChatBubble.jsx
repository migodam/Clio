import { useState, useEffect, useRef } from 'react'
import { usePetState } from '../context/PetStateContext'
import { API_BASE } from '../constants'

function timeAgo(ts) {
  const diff = Date.now() / 1000 - ts
  if (diff < 3600) return `${Math.round(diff / 60)} min ago`
  if (diff < 86400) return `${Math.round(diff / 3600)} h ago`
  return 'today'
}

function ChatBubble({ visible, onDismiss }) {
  const { requestState, resetSleepTimer } = usePetState()
  const [query, setQuery] = useState('')
  const [response, setResponse] = useState('')
  const [sources, setSources] = useState([])
  const [isStreaming, setIsStreaming] = useState(false)
  const [error, setError] = useState(null)
  const abortRef = useRef(null)
  const timedOutRef = useRef(false)
  const inputRef = useRef(null)
  const dismissTimerRef = useRef(null)

  // Auto-focus when shown
  useEffect(() => {
    if (visible && inputRef.current) {
      inputRef.current.focus()
    }
  }, [visible])

  // Auto-dismiss 15s after stream ends and a response or error exists
  useEffect(() => {
    if (!isStreaming && (response || error)) {
      dismissTimerRef.current = setTimeout(() => {
        if (onDismiss) onDismiss()
      }, 15000)
    }
    return () => {
      if (dismissTimerRef.current) clearTimeout(dismissTimerRef.current)
    }
  }, [isStreaming, response, error, onDismiss])

  const resetDismissTimer = () => {
    if (dismissTimerRef.current) clearTimeout(dismissTimerRef.current)
    dismissTimerRef.current = setTimeout(() => {
      if (onDismiss) onDismiss()
    }, 15000)
  }

  useEffect(() => {
    return () => { if (dismissTimerRef.current) clearTimeout(dismissTimerRef.current) }
  }, [])

  const send = async () => {
    if (!query.trim() || isStreaming) return

    resetSleepTimer()
    setIsStreaming(true)
    setResponse('')
    setSources([])
    setError(null)
    timedOutRef.current = false
    requestState('thinking')

    // Cancel any in-flight request
    if (abortRef.current) abortRef.current.abort()
    abortRef.current = new AbortController()

    // 30s hard timeout — flag before aborting so we can distinguish from user cancel
    const timeoutId = setTimeout(() => {
      timedOutRef.current = true
      abortRef.current.abort()
    }, 30000)

    try {
      const res = await fetch(`${API_BASE}/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query, stream: true }),
        signal: abortRef.current.signal,
      })

      if (!res.ok) {
        throw new Error(`HTTP ${res.status}`)
      }

      const reader = res.body.getReader()
      const decoder = new TextDecoder()
      let buffer = ''
      let hasContent = false

      // Switch pet to talking once we start receiving the stream body
      requestState('talking')

      outer: while (true) {
        const { done, value } = await reader.read()
        if (done) break

        buffer += decoder.decode(value, { stream: true })
        const lines = buffer.split('\n')
        buffer = lines.pop() // keep any incomplete trailing line

        for (const line of lines) {
          if (!line.startsWith('data: ')) continue
          const raw = line.slice(6).trim()

          if (raw === '[DONE]') {
            // Plain [DONE] sentinel — no structured payload
            break outer
          }

          try {
            const parsed = JSON.parse(raw)

            // Structured [DONE] message may carry sources
            if (parsed.done) {
              if (parsed.sources) setSources(parsed.sources)
              break outer
            }

            if (parsed.chunk) {
              setResponse(prev => prev + parsed.chunk)
              hasContent = true
            }

            // Sources may also arrive inline with chunks
            if (parsed.sources) setSources(parsed.sources)
          } catch {
            // Ignore malformed SSE lines
          }
        }
      }

      clearTimeout(timeoutId)

      if (!hasContent) {
        setError("I don't have anything on that yet")
      }

      requestState('idle')
    } catch (err) {
      clearTimeout(timeoutId)

      if (err.name === 'AbortError') {
        if (timedOutRef.current) {
          setError('That took too long, try a shorter question')
        }
        // If not timed out it was a user-initiated cancel — stay silent
      } else if (err instanceof TypeError) {
        setError("I can't reach my brain right now 🧠")
      } else {
        setError(`Error: ${err.message}`)
      }

      requestState('idle')
    } finally {
      setIsStreaming(false)
    }
  }

  const handleKey = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      send()
    }
  }

  // Hidden while not visible and no content to show
  if (!visible && !response && !isStreaming && !error) return null

  const displayContent = error || response

  return (
    <div
      style={{ width: '100%', padding: '4px', boxSizing: 'border-box' }}
      onClick={resetDismissTimer}
    >
      {/* Blinking cursor animation for streaming state */}
      <style>{`
        @keyframes clio-blink { 0%, 100% { opacity: 1; } 50% { opacity: 0; } }
        .clio-streaming-cursor { animation: clio-blink 0.8s step-end infinite; }
      `}</style>

      {displayContent && (
        <div style={{
          background: 'rgba(255,255,255,0.9)',
          borderRadius: 8,
          padding: '6px 8px',
          marginBottom: 4,
          fontSize: 12,
          maxHeight: 100,
          overflowY: 'auto',
          whiteSpace: 'pre-wrap',
        }}>
          {error ? (
            <span style={{ color: '#c00' }}>{error}</span>
          ) : (
            <>
              {response}
              {isStreaming && <span className="clio-streaming-cursor">▋</span>}
            </>
          )}

          {sources.length > 0 && (
            <div style={{ marginTop: 4 }}>
              {sources.map((s, i) => (
                <span key={i} style={{ fontSize: 10, display: 'block', opacity: 0.7 }}>
                  {s.file_name ? `📎 from: ${s.file_name}` : `🕐 from: ${timeAgo(s.timestamp)}`}
                </span>
              ))}
            </div>
          )}
        </div>
      )}

      {visible && (
        <div style={{ display: 'flex', gap: 4 }}>
          <input
            ref={inputRef}
            value={query}
            onChange={e => { setQuery(e.target.value); resetDismissTimer() }}
            onKeyDown={handleKey}
            placeholder="Ask Clio..."
            disabled={isStreaming}
            style={{
              flex: 1,
              fontSize: 11,
              padding: '2px 6px',
              borderRadius: 4,
              border: '1px solid #ccc',
            }}
          />
          <button
            onClick={send}
            disabled={isStreaming || !query.trim()}
            style={{ fontSize: 11, padding: '2px 8px', borderRadius: 4 }}
          >
            {isStreaming ? '…' : '→'}
          </button>
        </div>
      )}
    </div>
  )
}

export default ChatBubble
