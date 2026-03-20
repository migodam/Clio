import { useState, useEffect, useRef } from 'react'
import { SPRITE_CONFIG } from '../sprites'
import { usePetState } from '../context/PetStateContext'

function Pet({ onHover, onContextMenu }) {
  const { petState, resetSleepTimer, onAnimationComplete } = usePetState()
  const [frame, setFrame] = useState(0)
  const [usePlaceholder, setUsePlaceholder] = useState(true)
  const frameRef = useRef(0)

  // Sprite detection on mount
  useEffect(() => {
    fetch('/assets/sprites/idle/idle_000.png')
      .then(r => { if (r.ok) setUsePlaceholder(false) })
      .catch(() => {})
  }, [])

  // Animation loop — reset frame when state changes
  useEffect(() => {
    frameRef.current = 0
    setFrame(0)
    const config = SPRITE_CONFIG[petState] || SPRITE_CONFIG.idle
    const interval = setInterval(() => {
      frameRef.current = frameRef.current + 1
      if (frameRef.current >= config.frames) {
        if (!config.loop) {
          setFrame(config.frames - 1)  // render last frame first
          setTimeout(() => onAnimationComplete(petState), 0)  // then complete
          clearInterval(interval)
          return
        }
        frameRef.current = 0
      }
      setFrame(frameRef.current)
    }, 1000 / config.fps)
    return () => clearInterval(interval)
  }, [petState, onAnimationComplete])

  const config = SPRITE_CONFIG[petState] || SPRITE_CONFIG.idle

  const handleMouseDown = async (e) => {
    if (e.button !== 0) return
    resetSleepTimer()
    try {
      const { getCurrentWindow } = await import('@tauri-apps/api/window')
      await getCurrentWindow().startDragging()
    } catch {
      // not in Tauri env
    }
  }

  const handleContextMenu = (e) => {
    e.preventDefault()
    resetSleepTimer()
    if (onContextMenu) onContextMenu(e)
  }

  if (usePlaceholder) {
    return (
      <div
        style={{
          width: 120, height: 120,
          backgroundColor: config.placeholder,
          display: 'flex', flexDirection: 'column',
          alignItems: 'center', justifyContent: 'center',
          borderRadius: 12, userSelect: 'none', cursor: 'grab',
        }}
        onMouseDown={handleMouseDown}
        onMouseEnter={() => { resetSleepTimer(); if (onHover) onHover() }}
        onContextMenu={handleContextMenu}
      >
        <span style={{ fontSize: 11, fontWeight: 'bold' }}>{petState}</span>
        <span style={{ fontSize: 10, opacity: 0.7 }}>frame {frame + 1}/{config.frames}</span>
      </div>
    )
  }

  return (
    <img
      src={`/assets/sprites/${petState}/${petState}_${String(frame).padStart(3, '0')}.png`}
      style={{ width: 120, height: 120, userSelect: 'none', cursor: 'grab' }}
      alt={petState}
      draggable={false}
      onMouseDown={handleMouseDown}
      onMouseEnter={() => { resetSleepTimer(); if (onHover) onHover() }}
      onContextMenu={handleContextMenu}
    />
  )
}

export default Pet
