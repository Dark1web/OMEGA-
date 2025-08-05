import React from 'react'
import { motion } from 'framer-motion'
import { Shield, Zap, Globe } from 'lucide-react'
import { Navigation } from './Navigation'

const quickActions = [
  {
    name: 'Create Alert',
    icon: Zap,
    color: 'bg-red-500 hover:bg-red-600',
    action: () => console.log('Create alert')
  },
  {
    name: 'Emergency Mode',
    icon: Zap,
    color: 'bg-orange-500 hover:bg-orange-600',
    action: () => console.log('Emergency mode')
  },
  {
    name: 'Broadcast',
    icon: Globe,
    color: 'bg-blue-500 hover:bg-blue-600',
    action: () => console.log('Broadcast')
  }
]

export function Sidebar() {
  return (
    <motion.div
      initial={{ x: -280 }}
      animate={{ x: 0 }}
      className="flex h-screen w-70 flex-col bg-white dark:bg-gray-900 border-r border-gray-200 dark:border-gray-700"
    >
      {/* Logo */}
      <div className="flex h-16 items-center px-6 border-b border-gray-200 dark:border-gray-700">
        <div className="flex items-center">
          <Shield className="h-8 w-8 text-primary" />
          <span className="ml-2 text-xl font-bold text-gray-900 dark:text-white">
            SentinelX
          </span>
        </div>
      </div>

      {/* Quick Actions */}
      <div className="p-4 border-b border-gray-200 dark:border-gray-700">
        <h3 className="text-xs font-semibold text-gray-500 dark:text-gray-400 uppercase tracking-wide mb-3">
          Quick Actions
        </h3>
        <div className="grid grid-cols-3 gap-2">
          {quickActions.map((action) => (
            <motion.button
              key={action.name}
              whileHover={{ scale: 1.05 }}
              whileTap={{ scale: 0.95 }}
              onClick={action.action}
              className={`p-3 rounded-lg text-white transition-colors ${action.color}`}
              title={action.name}
            >
              <action.icon className="h-4 w-4 mx-auto" />
            </motion.button>
          ))}
        </div>
      </div>

      {/* Navigation */}
      <Navigation />

      {/* Status */}
      <div className="p-4 border-t border-gray-200 dark:border-gray-700">
        <div className="flex items-center justify-between text-sm">
          <div className="flex items-center">
            <div className="w-2 h-2 bg-green-500 rounded-full animate-pulse mr-2"></div>
            <span className="text-gray-600 dark:text-gray-400">System Online</span>
          </div>
          <span className="text-xs text-gray-500 dark:text-gray-500">v1.0.0</span>
        </div>
        
        {/* System Stats */}
        <div className="mt-3 grid grid-cols-2 gap-2 text-xs">
          <div className="bg-gray-50 dark:bg-gray-800 rounded p-2">
            <div className="text-gray-500 dark:text-gray-400">Active Alerts</div>
            <div className="font-semibold text-gray-900 dark:text-white">12</div>
          </div>
          <div className="bg-gray-50 dark:bg-gray-800 rounded p-2">
            <div className="text-gray-500 dark:text-gray-400">Users Online</div>
            <div className="font-semibold text-gray-900 dark:text-white">1.2k</div>
          </div>
        </div>
      </div>
    </motion.div>
  )
}

export default Sidebar