import { useEffect, useState } from 'react'
import { Routes, Route, Navigate } from 'react-router-dom'
import { getCurrentWindow } from '@tauri-apps/api/window'
import { PetWindowProvider } from './context/PetWindowContext'
import DebugRuntime from './components/DebugRuntime'
import PetRoute from './routes/PetRoute'
import ControlRoute from './routes/ControlRoute'
import OnboardingRoute from './routes/OnboardingRoute'
import { pushDebugLog } from './debugLog'

function resolveInitialWindowLabel() {
  try {
    return getCurrentWindow().label
  } catch {
    return 'browser'
  }
}

function OnboardingGuard({ children }) {
  const onboarded = localStorage.getItem('clio_onboarded') === 'true'
  if (!onboarded) return <Navigate to="/onboarding" replace />
  return children
}

export default function App() {
  const [windowLabel, setWindowLabel] = useState(resolveInitialWindowLabel)

  useEffect(() => {
    let mounted = true

    try {
      const label = getCurrentWindow().label
      if (mounted) {
        setWindowLabel(label)
        pushDebugLog({ source: 'app', message: `Resolved Tauri window label: ${label}` })
      }
    } catch {
      if (mounted) {
        setWindowLabel('browser')
      }
    }

    return () => {
      mounted = false
    }
  }, [])

  if (windowLabel === 'pet') {
    return (
      <PetWindowProvider>
        <DebugRuntime />
        <PetRoute />
      </PetWindowProvider>
    )
  }

  return (
    <PetWindowProvider>
      <DebugRuntime />
      <Routes>
        <Route path="/" element={<Navigate to="/control" replace />} />
        <Route path="/onboarding" element={<OnboardingRoute />} />
        <Route path="/pet" element={<PetRoute />} />
        <Route path="/control/*" element={
          <OnboardingGuard>
            <ControlRoute />
          </OnboardingGuard>
        } />
      </Routes>
    </PetWindowProvider>
  )
}
