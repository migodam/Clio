import { useState, useEffect } from 'react'
import { listen } from '@tauri-apps/api/event'
import { PetStateProvider } from '../context/PetStateContext'
import Pet from '../components/Pet'
import ChatBubble from '../components/ChatBubble'
import MemoryPanel from '../components/MemoryPanel'
import DropZone from '../components/DropZone'
import { useBackendReady } from '../hooks/useBackendReady'

export default function PetRoute() {
  const [showInput, setShowInput] = useState(false)
  const [showPanel, setShowPanel] = useState(false)
  const { ready, error } = useBackendReady()

  useEffect(() => {
    let cancelled = false
    let unlisten = null

    listen('tray-action', (e) => {
      if (e.payload === 'memory') setShowPanel(true)
    }).then(fn => {
      if (cancelled) {
        fn()  // immediately unlisten if already unmounted
      } else {
        unlisten = fn
      }
    }).catch(() => {})  // ignore listen errors

    return () => {
      cancelled = true
      if (unlisten) unlisten()
    }
  }, [])

  if (!ready) return (
    <div style={{ display:'flex', alignItems:'center', justifyContent:'center', height:'100vh', fontSize:12, color:'#555' }}>
      {error ? <div style={{ color:'#c00', textAlign:'center', padding:8 }}>⚠️ {error}</div> : <div>Starting...</div>}
    </div>
  )

  return (
    <PetStateProvider>
      <DropZone>
        <div style={{ display:'flex', flexDirection:'column', alignItems:'center', height:'100vh', position:'relative' }}>
          <Pet onHover={() => setShowInput(true)} onContextMenu={() => setShowPanel(true)} />
          <ChatBubble visible={showInput} onDismiss={() => setShowInput(false)} />
          <MemoryPanel show={showPanel} onClose={() => setShowPanel(false)} />
        </div>
      </DropZone>
    </PetStateProvider>
  )
}
