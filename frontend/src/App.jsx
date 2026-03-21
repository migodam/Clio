import { Routes, Route, Navigate } from 'react-router-dom'
import { PetWindowProvider } from './context/PetWindowContext'
import PetRoute from './routes/PetRoute'
import ControlRoute from './routes/ControlRoute'
import OnboardingRoute from './routes/OnboardingRoute'

function OnboardingGuard({ children }) {
  const onboarded = localStorage.getItem('clio_onboarded') === 'true'
  if (!onboarded) return <Navigate to="/onboarding" replace />
  return children
}

export default function App() {
  return (
    <PetWindowProvider>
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
