import { useState, useEffect } from 'react'
import { listen } from '@tauri-apps/api/event'
import { PetStateProvider } from './context/PetStateContext'
import Pet from './components/Pet'
import ChatBubble from './components/ChatBubble'
import Settings from './components/Settings'
import MemoryPanel from './components/MemoryPanel'
import DropZone from './components/DropZone'
import { useBackendReady } from './hooks/useBackendReady'

function App() {
  const [showSettings, setShowSettings] = useState(false)
  const [showInput, setShowInput] = useState(false)
  const [showPanel, setShowPanel] = useState(false)
  const { ready, error } = useBackendReady()

  useEffect(() => {
    let unlisten
    listen('tray-action', (e) => {
      if (e.payload === 'memory') setShowPanel(true)
      if (e.payload === 'settings') setShowSettings(true)
    }).then(fn => { unlisten = fn })
    return () => { if (unlisten) unlisten() }
  }, [])

  if (!ready) {
    return (
      <div style={{
        display: 'flex', flexDirection: 'column',
        alignItems: 'center', justifyContent: 'center',
        height: '100vh', fontSize: 12, color: '#555',
      }}>
        {error ? (
          <div style={{ color: '#c00', textAlign: 'center', padding: 8 }}>
            <div>⚠️ {error}</div>
            <div style={{ fontSize: 10, marginTop: 4, opacity: 0.7 }}>
              Make sure the backend is running
            </div>
          </div>
        ) : (
          <div>⏳ Starting up...</div>
        )}
      </div>
    )
  }

  return (
    <PetStateProvider>
      <DropZone>
        <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', height: '100vh', position: 'relative' }}>
          <button
            onClick={() => setShowSettings(true)}
            style={{ position: 'absolute', top: 4, right: 4, background: 'none', border: 'none', cursor: 'pointer', fontSize: 14, padding: 2, lineHeight: 1 }}
            title="Settings"
          >
            ⚙️
          </button>
          <Pet
            onHover={() => setShowInput(true)}
            onContextMenu={() => setShowPanel(true)}
          />
          <ChatBubble visible={showInput} onDismiss={() => setShowInput(false)} />
          <MemoryPanel show={showPanel} onClose={() => setShowPanel(false)} />
          {showSettings && <Settings onClose={() => setShowSettings(false)} />}
        </div>
      </DropZone>
    </PetStateProvider>
  )
}

export default App
