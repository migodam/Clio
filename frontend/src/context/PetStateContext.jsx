import React, { createContext, useContext, useState, useRef, useCallback, useEffect } from 'react'
import { SPRITE_CONFIG, STATE_PRIORITY } from '../sprites'

export const PetStateContext = createContext()

export function PetStateProvider({ children }) {
  const [petState, setPetState] = useState('idle')
  const prevStateRef = useRef('idle')
  const sleepTimerRef = useRef(null)

  const resetSleepTimer = useCallback(() => {
    if (sleepTimerRef.current) clearTimeout(sleepTimerRef.current)
    sleepTimerRef.current = setTimeout(() => {
      setPetState('sleep')
    }, 30 * 60 * 1000)
  }, [])

  useEffect(() => {
    resetSleepTimer()
    return () => { if (sleepTimerRef.current) clearTimeout(sleepTimerRef.current) }
  }, [resetSleepTimer])

  const requestState = useCallback((newState) => {
    setPetState(current => {
      if (STATE_PRIORITY[newState] >= STATE_PRIORITY[current]) {
        if (!SPRITE_CONFIG[newState]?.loop) {
          prevStateRef.current = current
        }
        return newState
      }
      return current
    })
  }, [])

  const onAnimationComplete = useCallback((completedState) => {
    if (!SPRITE_CONFIG[completedState]?.loop) {
      const target = prevStateRef.current || 'idle'
      prevStateRef.current = 'idle'  // clear so it doesn't persist
      setPetState(target)
    }
  }, [])

  return (
    <PetStateContext.Provider value={{ petState, requestState, resetSleepTimer, onAnimationComplete }}>
      {children}
    </PetStateContext.Provider>
  )
}

export function usePetState() {
  const ctx = useContext(PetStateContext)
  if (ctx === undefined) throw new Error('usePetState must be used within PetStateProvider')
  return ctx
}
