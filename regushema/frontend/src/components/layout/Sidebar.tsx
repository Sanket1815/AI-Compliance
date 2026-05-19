import { FileText, LayoutDashboard } from 'lucide-react'
import { Link, useLocation } from 'react-router-dom'

const navItems = [
  { href: '/', icon: LayoutDashboard, label: 'Dashboard' },
  { href: '/workspace', icon: FileText, label: 'Workspace' },
]

export function Sidebar() {
  const location = useLocation()

  return (
    <aside className="w-14 flex flex-col items-center py-4 border-r border-surface-border bg-surface-raised shrink-0 gap-1">
      {navItems.map((item) => {
        const Icon = item.icon
        const active = location.pathname === item.href
        return (
          <Link
            key={item.href}
            to={item.href}
            title={item.label}
            aria-label={item.label}
            className={`w-10 h-10 flex items-center justify-center rounded-lg transition-colors ${
              active
                ? 'bg-brand-500 text-white'
                : 'text-gray-500 hover:text-white hover:bg-surface-overlay'
            }`}
          >
            <Icon className="w-5 h-5" />
          </Link>
        )
      })}
    </aside>
  )
}
