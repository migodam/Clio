import { NavLink } from 'react-router-dom'

const items = [
  { to: '/control', label: 'Home', icon: '⌂', end: true },
  { to: '/control/activity', label: 'Activity', icon: '📊' },
  { to: '/control/memory', label: 'Memory', icon: '📌' },
  { to: '/control/settings', label: 'Settings', icon: '⚙️' },
]

export default function Sidebar() {
  return (
    <nav style={{ width: 200, minHeight: '100vh', background: '#1a1a2e', padding: '24px 0', display: 'flex', flexDirection: 'column', gap: 4 }}>
      <div style={{ color: '#fff', fontWeight: 'bold', fontSize: 18, padding: '0 20px 24px' }}>Clio</div>
      {items.map(({ to, label, icon, end }) => (
        <NavLink key={to} to={to} end={end} style={({ isActive }) => ({
          display: 'flex', alignItems: 'center', gap: 10,
          padding: '10px 20px', color: isActive ? '#fff' : '#aaa',
          background: isActive ? 'rgba(255,255,255,0.1)' : 'transparent',
          borderLeft: isActive ? '3px solid #7EB8F7' : '3px solid transparent',
          textDecoration: 'none', fontSize: 14, borderRadius: '0 6px 6px 0',
        })}>
          <span>{icon}</span><span>{label}</span>
        </NavLink>
      ))}
    </nav>
  )
}
