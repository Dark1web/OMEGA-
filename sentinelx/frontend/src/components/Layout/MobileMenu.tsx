import React from 'react'
import { motion } from 'framer-motion'
import { Link, useLocation } from 'react-router-dom'
import { X, Shield } from 'lucide-react'
import { useAppStore } from '@/store/useAppStore'

const navigation = [
  { name: 'Dashboard', href: '/dashboard' },
  { name: 'Alerts', href: '/alerts' },
  { name: 'Reports', href: '/reports' },
  { name: 'Map', href: '/map' },
  { name: 'Analytics', href: '/analytics' },
  { name: 'Communications', href: '/communications' },
  { name: 'Users', href: '/users' },
  { name: 'Settings', href: '/settings' }
]

export function MobileMenu() {
  const location = useLocation()
  const { setSidebarOpen } = useAppStore()

  const isActive = (path: string) => {
    return location.pathname === path || location.pathname.startsWith(path + '/')
  }

  return (
    <motion.div
      initial={{ x: -280 }}
      animate={{ x: 0 }}
      exit={{ x: -280 }}
      transition={{ type: "spring", damping: 30, stiffness: 300 }}
      className="flex h-screen w-70 flex-col bg-white dark:bg-gray-900 border-r border-gray-200 dark:border-gray-700"
    >
      {/* Header */}
      <div className="flex h-16 items-center justify-between px-6 border-b border-gray-200 dark:border-gray-700">
        <div className="flex items-center">
          <Shield className="h-8 w-8 text-primary" />
          <span className="ml-2 text-xl font-bold text-gray-900 dark:text-white">
            SentinelX
          </span>
        </div>
        <button
          onClick={() => setSidebarOpen(false)}
          className="p-2 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-800 transition-colors"
        >
          <X className="h-5 w-5 text-gray-600 dark:text-gray-300" />
        </button>
      </div>

      {/* Navigation */}
      <nav className="flex-1 p-4 space-y-1">
        {navigation.map((item) => {
          const active = isActive(item.href)
          return (
            <Link
              key={item.name}
              to={item.href}
              onClick={() => setSidebarOpen(false)}
              className={`block px-3 py-2 text-sm font-medium rounded-lg transition-colors ${
                active
                  ? 'bg-primary text-white'
                  : 'text-gray-700 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-800'
              }`}
            >
              {item.name}
            </Link>
          )
        })}
      </nav>
    </motion.div>
  )
}

export default MobileMenu