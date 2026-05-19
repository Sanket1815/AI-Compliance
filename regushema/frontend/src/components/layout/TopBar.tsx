import { Shield, Activity } from 'lucide-react'
import { Link, useLocation } from 'react-router-dom'

export function TopBar() {
  const location = useLocation()

  const navItems = [
    { href: '/', label: 'Dashboard' },
    { href: '/workspace', label: 'Workspace' },
    { href: '/rulebooks', label: 'Rulebooks' },
  ]

  return (
    <header className="h-14 flex items-center justify-between px-6 border-b border-surface-border bg-surface-raised shrink-0">
      <div className="flex items-center gap-3">
        <Shield className="w-6 h-6 text-brand-500" />
        <span className="font-semibold text-white text-lg tracking-tight">ReguSchema</span>
      </div>

      <nav className="flex items-center gap-1">
        {navItems.map((item) => (
          <Link
            key={item.href}
            to={item.href}
            className={`px-3 py-1.5 rounded-md text-sm font-medium transition-colors ${
              location.pathname === item.href
                ? 'bg-surface-overlay text-white'
                : 'text-gray-400 hover:text-white hover:bg-surface-hover'
            }`}
          >
            {item.label}
          </Link>
        ))}
      </nav>

      <div className="flex items-center gap-2">
        <Activity className="w-4 h-4 text-green-400" />
        <span className="text-xs text-gray-400 font-mono">v1.0.0</span>
      </div>
    </header>
  )
}
