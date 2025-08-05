import React from 'react'
import { Link, useLocation } from 'react-router-dom'
import { motion } from 'framer-motion'
import { 
  LayoutDashboard, 
  AlertTriangle, 
  FileText, 
  Map, 
  Settings, 
  Users, 
  BarChart3, 
  Shield,
  Zap,
  Globe,
  MessageSquare
} from 'lucide-react'

const navigation = [
  {
    name: 'Dashboard',
    href: '/dashboard',
    icon: LayoutDashboard,
    description: 'Overview and metrics'
  },
  {
    name: 'Alerts',
    href: '/alerts',
    icon: AlertTriangle,
    description: 'Active disaster alerts',
    badge: '3'
  },
  {
    name: 'Reports',
    href: '/reports',
    icon: FileText,
    description: 'Community reports'
  },
  {
    name: 'Map',
    href: '/map',
    icon: Map,
    description: 'Interactive disaster map'
  },
  {
    name: 'Analytics',
    href: '/analytics',
    icon: BarChart3,
    description: 'Data insights'
  },
  {
    name: 'Communications',
    href: '/communications',
    icon: MessageSquare,
    description: 'Emergency communications'
  },
  {
    name: 'Users',
    href: '/users',
    icon: Users,
    description: 'User management'
  },
  {
    name: 'Settings',
    href: '/settings',
    icon: Settings,
    description: 'System configuration'
  }
]

export function Navigation() {
  const location = useLocation()

  const isActive = (path: string) => {
    return location.pathname === path || location.pathname.startsWith(path + '/')
  }

  return (
    <nav className="flex-1 p-4 space-y-1 overflow-y-auto custom-scrollbar">
      <h3 className="text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase tracking-wide mb-3">
        Navigation
      </h3>
      {navigation.map((item) => {
        const active = isActive(item.href)
        return (
          <Link
            key={item.name}
            to={item.href}
            className={`group flex items-center px-3 py-2 text-sm font-medium rounded-lg transition-all duration-200 ${
              active
                ? 'bg-primary text-white shadow-lg'
                : 'text-gray-700 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-800'
            }`}
          >
            <item.icon
              className={`mr-3 h-5 w-5 transition-colors ${
                active ? 'text-white' : 'text-gray-400 group-hover:text-gray-500'
              }`}
            />
            <div className="flex-1">
              <div className="flex items-center justify-between">
                <span>{item.name}</span>
                {item.badge && (
                  <span className={`ml-2 inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium ${
                    active 
                      ? 'bg-white/20 text-white' 
                      : 'bg-red-100 text-red-800 dark:bg-red-900/20 dark:text-red-300'
                  }`}>
                    {item.badge}
                  </span>
                )}
              </div>
              {!active && (
                <p className="text-xs text-gray-500 dark:text-gray-400 mt-0.5">
                  {item.description}
                </p>
              )}
            </div>
          </Link>
        )
      })}
    </nav>
  )
}

export default Navigation 