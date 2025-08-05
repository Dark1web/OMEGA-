import React from 'react'
import { motion } from 'framer-motion'
import { AlertTriangle, Plus } from 'lucide-react'

export function AlertsPage() {
  return (
    <div className="space-y-6">
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        className="flex items-center justify-between"
      >
        <div>
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">
            Disaster Alerts
          </h1>
          <p className="text-gray-600 dark:text-gray-400">
            Monitor and manage active disaster alerts
          </p>
        </div>
        <button className="inline-flex items-center px-4 py-2 bg-primary text-white rounded-lg hover:bg-primary/90 transition-colors">
          <Plus className="h-4 w-4 mr-2" />
          Create Alert
        </button>
      </motion.div>

      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.1 }}
        className="bg-white dark:bg-gray-800 rounded-lg p-8 text-center"
      >
        <AlertTriangle className="h-16 w-16 text-gray-400 mx-auto mb-4" />
        <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-2">
          Alerts Page Coming Soon
        </h3>
        <p className="text-gray-600 dark:text-gray-400">
          This page will show real-time disaster alerts and management tools.
        </p>
      </motion.div>
    </div>
  )
}

export default AlertsPage