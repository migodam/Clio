import { createContext, useContext, useState, useCallback } from 'react'
import { invoke } from '@tauri-apps/api/core'

const PetWindowContext = createContext(null)

export function PetWindowProvider({ children }) {
  const [isPetRunning, setIsPetRunning] = useState(false)
  const [petError, setPetError] = useState(null)

  const launchPet = useCallback(async () => {
    try {
      await invoke('launch_pet')
      setIsPetRunning(true)
      localStorage.setItem('clio_pet_running', 'true')
      setPetError(null)
    } catch (e) {
      setPetError(String(e))
    }
  }, [])

  const stopPet = useCallback(async () => {
    try {
      await invoke('close_pet')
      setIsPetRunning(false)
      localStorage.setItem('clio_pet_running', 'false')
      setPetError(null)
    } catch (e) {
      setPetError(String(e))
    }
  }, [])

  return (
    <PetWindowContext.Provider value={{ isPetRunning, launchPet, stopPet, petError }}>
      {children}
    </PetWindowContext.Provider>
  )
}

export function usePetWindow() {
  const ctx = useContext(PetWindowContext)
  if (!ctx) throw new Error('usePetWindow must be used inside PetWindowProvider')
  return ctx
}
