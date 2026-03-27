import { Outlet } from 'react-router-dom'
import Sidebar from './Sidebar'
import DebugPanel from '../components/DebugPanel'

export default function ControlShell() {
  return (
    <div style={{ display: 'flex', minHeight: '100vh', background: '#f5f6fa' }}>
      <Sidebar />
      <main style={{ flex: 1, padding: 32, overflowY: 'auto' }}>
        <Outlet />
        <DebugPanel />
      </main>
    </div>
  )
}
