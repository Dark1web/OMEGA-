import React from 'react'
import { motion } from 'framer-motion'
import { MessageSquare } from 'lucide-react'

export function CommunicationsPage() {
  return (
    <div className="space-y-6">
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        className="flex items-center justify-between"
      >
        <div>
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">
            Emergency Communications
          </h1>
          <p className="text-gray-600 dark:text-gray-400">
            Real-time emergency communication channels
          </p>
        </div>
      </motion.div>

      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.1 }}
        className="bg-white dark:bg-gray-800 rounded-lg p-8 text-center"
      >
        <MessageSquare className="h-16 w-16 text-gray-400 mx-auto mb-4" />
        <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-2">
          Communications Coming Soon
        </h3>
        <p className="text-gray-600 dark:text-gray-400">
          Emergency communication features will be available here.
        </p>
      </motion.div>
    </div>
  )
}

export default CommunicationsPage