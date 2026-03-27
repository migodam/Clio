import { createContext, useContext, useState, useCallback, useEffect } from 'react'
import { invoke } from '@tauri-apps/api/core'
import { pushDebugLog } from '../debugLog'

const PetWindowContext = createContext(null)

export function PetWindowProvider({ children }) {
  const [isPetRunning, setIsPetRunning] = useState(false)
  const [petError, setPetError] = useState(null)
  const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms))

  const refreshPetState = useCallback(async () => {
    try {
      const running = await invoke('get_pet_running')
      setIsPetRunning(Boolean(running))
      setPetError(null)
      pushDebugLog({ source: 'pet-context', message: `get_pet_running -> ${Boolean(running)}` })
      return Boolean(running)
    } catch (e) {
      setPetError(String(e))
      setIsPetRunning(false)
      pushDebugLog({ level: 'error', source: 'pet-context', message: `get_pet_running failed: ${String(e)}` })
      return false
    }
  }, [])

  const waitForPetState = useCallback(async (shouldBeRunning) => {
    for (let attempt = 0; attempt < 20; attempt += 1) {
      const running = await refreshPetState()
      if (running === shouldBeRunning) return true
      await sleep(200)
    }
    return false
  }, [refreshPetState])

  useEffect(() => {
    refreshPetState()
    const id = setInterval(refreshPetState, 2000)
    return () => clearInterval(id)
  }, [refreshPetState])

  const launchPet = useCallback(async () => {
    try {
      pushDebugLog({ source: 'pet-context', message: 'invoke launch_pet' })
      await invoke('launch_pet')
      const launched = await waitForPetState(true)
      if (!launched) {
        setPetError('Pet window did not become visible in time.')
        pushDebugLog({ level: 'error', source: 'pet-context', message: 'Pet window did not become visible in time.' })
      }
    } catch (e) {
      setPetError(String(e))
      pushDebugLog({ level: 'error', source: 'pet-context', message: `launch_pet failed: ${String(e)}` })
    }
  }, [waitForPetState])

  const stopPet = useCallback(async () => {
    try {
      pushDebugLog({ source: 'pet-context', message: 'invoke close_pet' })
      await invoke('close_pet')
      const stopped = await waitForPetState(false)
      if (!stopped) {
        setPetError('Pet window is still reported as visible.')
        pushDebugLog({ level: 'warn', source: 'pet-context', message: 'Pet window is still reported as visible.' })
      }
    } catch (e) {
      setPetError(String(e))
      pushDebugLog({ level: 'error', source: 'pet-context', message: `close_pet failed: ${String(e)}` })
    }
  }, [waitForPetState])

  return (
    <PetWindowContext.Provider value={{ isPetRunning, launchPet, stopPet, petError, refreshPetState }}>
      {children}
    </PetWindowContext.Provider>
  )
}

export function usePetWindow() {
  const ctx = useContext(PetWindowContext)
  if (!ctx) throw new Error('usePetWindow must be used inside PetWindowProvider')
  return ctx
}
