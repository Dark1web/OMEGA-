import React from 'react'
import { motion } from 'framer-motion'
import { FileText, Plus } from 'lucide-react'

export function ReportsPage() {
  return (
    <div className="space-y-6">
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        className="flex items-center justify-between"
      >
        <div>
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">
            Community Reports
          </h1>
          <p className="text-gray-600 dark:text-gray-400">
            View and verify community disaster reports
          </p>
        </div>
        <button className="inline-flex items-center px-4 py-2 bg-primary text-white rounded-lg hover:bg-primary/90 transition-colors">
          <Plus className="h-4 w-4 mr-2" />
          New Report
        </button>
      </motion.div>

      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.1 }}
        className="bg-white dark:bg-gray-800 rounded-lg p-8 text-center"
      >
        <FileText className="h-16 w-16 text-gray-400 mx-auto mb-4" />
        <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-2">
          Reports Page Coming Soon
        </h3>
        <p className="text-gray-600 dark:text-gray-400">
          This page will show community reports and verification tools.
        </p>
      </motion.div>
    </div>
  )
}

export default ReportsPage