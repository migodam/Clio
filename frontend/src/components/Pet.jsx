import { useState, useEffect, useRef } from 'react'
import { SPRITE_CONFIG } from '../sprites'
import { usePetState } from '../context/PetStateContext'

function Pet({ onHover, onClick, onContextMenu }) {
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

  const handleContextMenu = (e) => {
    e.preventDefault()
    e.stopPropagation()
    resetSleepTimer()
    if (onContextMenu) onContextMenu(e)
  }

  const handleClick = (e) => {
    e.stopPropagation()
    resetSleepTimer()
    if (onClick) onClick(e)
  }

  if (usePlaceholder) {
    return (
      <div
        style={{
          width: 120,
          height: 120,
          background: `radial-gradient(circle at 30% 30%, #fff 0%, ${config.placeholder} 65%)`,
          border: '2px solid rgba(255,255,255,0.75)',
          display: 'flex', flexDirection: 'column',
          alignItems: 'center', justifyContent: 'center',
          borderRadius: 999,
          boxShadow: '0 10px 24px rgba(0,0,0,0.18)',
          userSelect: 'none',
          cursor: 'pointer',
        }}
        onMouseEnter={() => { resetSleepTimer(); if (onHover) onHover() }}
        onClick={handleClick}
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
      style={{ width: 120, height: 120, userSelect: 'none', cursor: 'pointer', filter: 'drop-shadow(0 10px 24px rgba(0,0,0,0.2))' }}
      alt={petState}
      draggable={false}
      onMouseEnter={() => { resetSleepTimer(); if (onHover) onHover() }}
      onClick={handleClick}
      onContextMenu={handleContextMenu}
    />
  )
}

export default Pet
