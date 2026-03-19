import { useState } from 'react'
import Pet from './components/Pet'
import ChatBubble from './components/ChatBubble'
import Settings from './components/Settings'

function App() {
  const [showSettings, setShowSettings] = useState(false)

  return (
    <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', height: '100vh', position: 'relative' }}>
      <button
        onClick={() => setShowSettings(true)}
        style={{ position: 'absolute', top: 4, right: 4, background: 'none', border: 'none', cursor: 'pointer', fontSize: 14, padding: 2, lineHeight: 1 }}
        title="Settings"
      >
        ⚙️
      </button>
      <Pet />
      <ChatBubble />
      {showSettings && <Settings onClose={() => setShowSettings(false)} />}
    </div>
  )
}

export default App
