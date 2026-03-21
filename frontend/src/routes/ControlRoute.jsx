import { Routes, Route } from 'react-router-dom'
import ControlShell from '../control/layout/ControlShell'
import HomePage from '../control/pages/HomePage'
import ActivityPage from '../control/pages/ActivityPage'
import MemoryPage from '../control/pages/MemoryPage'
import SettingsPage from '../control/pages/SettingsPage'

export default function ControlRoute() {
  return (
    <Routes>
      <Route element={<ControlShell />}>
        <Route index element={<HomePage />} />
        <Route path="activity" element={<ActivityPage />} />
        <Route path="memory" element={<MemoryPage />} />
        <Route path="settings" element={<SettingsPage />} />
      </Route>
    </Routes>
  )
}
