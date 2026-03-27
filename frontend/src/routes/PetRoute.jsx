import { useState, useEffect } from 'react'
import { invoke } from '@tauri-apps/api/core'
import { listen } from '@tauri-apps/api/event'
import { getCurrentWindow } from '@tauri-apps/api/window'
import { PetStateProvider } from '../context/PetStateContext'
import Pet from '../components/Pet'
import ChatBubble from '../components/ChatBubble'
import MemoryPanel from '../components/MemoryPanel'
import DropZone from '../components/DropZone'
import { pushDebugLog } from '../debugLog'

const actionButtonStyle = {
  border: 'none',
  borderRadius: 8,
  padding: '8px 10px',
  cursor: 'pointer',
  textAlign: 'left',
  fontSize: 12,
}

export default function PetRoute() {
  const [showInput, setShowInput] = useState(false)
  const [showPanel, setShowPanel] = useState(false)
  const [showMenu, setShowMenu] = useState(false)
  const [bootError, setBootError] = useState(null)

  useEffect(() => {
    pushDebugLog({ source: 'pet-route', message: 'Pet route mounted' })
    let cancelled = false
    let unlisten = null

    listen('tray-action', (e) => {
      pushDebugLog({ source: 'pet-route', message: `tray-action: ${String(e.payload)}` })
      if (e.payload === 'memory') {
        setShowMenu(false)
        setShowPanel(true)
      }
    }).then((fn) => {
      if (cancelled) {
        fn()
      } else {
        unlisten = fn
      }
    }).catch(() => {})

    return () => {
      cancelled = true
      if (unlisten) unlisten()
    }
  }, [])

  useEffect(() => {
    let mounted = true

    pushDebugLog({ source: 'pet-route', message: 'invoke pet_window_ready' })
    invoke('pet_window_ready')
      .then(() => {
        if (mounted) {
          setBootError(null)
          pushDebugLog({ source: 'pet-route', message: 'pet_window_ready resolved' })
        }
      })
      .catch((error) => {
        if (mounted) setBootError(String(error))
        pushDebugLog({ level: 'error', source: 'pet-route', message: `pet_window_ready failed: ${String(error)}` })
      })

    return () => {
      mounted = false
    }
  }, [])

  useEffect(() => {
    const root = document.getElementById('root')
    const htmlStyle = document.documentElement.style.background
    const bodyStyle = document.body.style.background
    const bodyMargin = document.body.style.margin
    const bodyOverflow = document.body.style.overflow
    const rootStyle = root?.style.background

    document.documentElement.style.background = 'transparent'
    document.body.style.background = 'transparent'
    document.body.style.margin = '0'
    document.body.style.overflow = 'hidden'
    if (root) root.style.background = 'transparent'

    return () => {
      document.documentElement.style.background = htmlStyle
      document.body.style.background = bodyStyle
      document.body.style.margin = bodyMargin
      document.body.style.overflow = bodyOverflow
      if (root) root.style.background = rootStyle || ''
    }
  }, [])

  const handleStageDrag = async (event) => {
    if (event.button !== 0) return
    try {
      pushDebugLog({ source: 'pet-route', message: 'startDragging from handle' })
      await getCurrentWindow().startDragging()
    } catch {
      // Ignore outside Tauri.
    }
  }

  return (
    <PetStateProvider>
      <DropZone>
        <div
          style={{
            width: '100vw',
            height: '100vh',
            display: 'flex',
            alignItems: 'flex-end',
            justifyContent: 'center',
            position: 'relative',
            background: 'transparent',
            overflow: 'hidden',
          }}
        >
          <div
            style={{
              width: 190,
              height: 260,
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              justifyContent: 'flex-start',
              position: 'relative',
              pointerEvents: 'auto',
              background: 'transparent',
            }}
          >
            <div
              data-tauri-drag-region
              onMouseDown={handleStageDrag}
              style={{
                width: 92,
                height: 18,
                marginTop: 4,
                marginBottom: 10,
                borderRadius: 999,
                background: 'rgba(255,255,255,0.72)',
                color: '#334155',
                fontSize: 10,
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                cursor: 'grab',
                userSelect: 'none',
                boxShadow: '0 4px 12px rgba(0,0,0,0.08)',
              }}
            >
              Drag Clio
            </div>

            {showMenu && (
              <div
                style={{
                  position: 'absolute',
                  top: 30,
                  right: 0,
                  width: 150,
                  padding: 8,
                  borderRadius: 12,
                  background: 'rgba(255,255,255,0.96)',
                  boxShadow: '0 12px 30px rgba(15,23,42,0.18)',
                  zIndex: 30,
                  display: 'flex',
                  flexDirection: 'column',
                  gap: 6,
                }}
              >
                <button
                  onClick={() => {
                    pushDebugLog({ source: 'pet-route', message: 'Quick menu -> Chat' })
                    setShowInput((v) => !v)
                    setShowMenu(false)
                  }}
                  style={{ ...actionButtonStyle, background: '#eff6ff' }}
                >
                  Chat
                </button>
                <button
                  onClick={() => {
                    pushDebugLog({ source: 'pet-route', message: 'Quick menu -> Memory' })
                    setShowPanel(true)
                    setShowMenu(false)
                  }}
                  style={{ ...actionButtonStyle, background: '#f8fafc' }}
                >
                  Memory
                </button>
                <button
                  onClick={() => {
                    pushDebugLog({ source: 'pet-route', message: 'Quick menu -> Open Control' })
                    invoke('show_control_panel').catch(() => {})
                    setShowMenu(false)
                  }}
                  style={{ ...actionButtonStyle, background: '#f8fafc' }}
                >
                  Open Control
                </button>
                <button
                  onClick={() => {
                    pushDebugLog({ source: 'pet-route', message: 'Quick menu -> Restart Backend' })
                    invoke('restart_backend').catch(() => {})
                    setShowMenu(false)
                  }}
                  style={{ ...actionButtonStyle, background: '#fef3c7' }}
                >
                  Restart Backend
                </button>
                <button
                  onClick={() => {
                    pushDebugLog({ source: 'pet-route', message: 'Quick menu -> Hide Pet' })
                    invoke('close_pet').catch(() => {})
                    setShowMenu(false)
                  }}
                  style={{ ...actionButtonStyle, background: '#fee2e2' }}
                >
                  Hide Pet
                </button>
              </div>
            )}

            {bootError && (
              <div
                style={{
                  position: 'absolute',
                  top: 26,
                  left: 0,
                  right: 0,
                  margin: '0 auto',
                  width: 170,
                  padding: '6px 8px',
                  borderRadius: 10,
                  background: 'rgba(255,255,255,0.95)',
                  color: '#b91c1c',
                  fontSize: 11,
                  zIndex: 20,
                }}
              >
                {bootError}
              </div>
            )}

            <Pet
              onHover={() => {}}
              onClick={() => {
                pushDebugLog({ source: 'pet-route', message: 'Pet click -> toggle chat' })
                setShowMenu(false)
                setShowInput((visible) => !visible)
              }}
              onContextMenu={() => {
                pushDebugLog({ source: 'pet-route', message: 'Pet right click -> toggle quick menu' })
                setShowInput(false)
                setShowMenu((visible) => !visible)
              }}
            />
            <ChatBubble visible={showInput} onDismiss={() => setShowInput(false)} />
            <MemoryPanel show={showPanel} onClose={() => setShowPanel(false)} />
          </div>
        </div>
      </DropZone>
    </PetStateProvider>
  )
}
