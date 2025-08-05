import React, { useState } from 'react'
import { motion } from 'framer-motion'
import { Map, Layers, Search } from 'lucide-react'
import { SplineMapTransition } from '@/components/Spline/SplineMapTransition'

export function MapPage() {
  const [showTransition, setShowTransition] = useState(true)

  return (
    <div className="space-y-6 h-full">
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        className="flex items-center justify-between"
      >
        <div>
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">
            Disaster Map
          </h1>
          <p className="text-gray-600 dark:text-gray-400">
            Interactive map showing real-time disaster information
          </p>
        </div>
        <div className="flex items-center space-x-2">
          <button className="inline-flex items-center px-4 py-2 bg-gray-100 dark:bg-gray-800 text-gray-700 dark:text-gray-300 rounded-lg hover:bg-gray-200 dark:hover:bg-gray-700 transition-colors">
            <Layers className="h-4 w-4 mr-2" />
            Layers
          </button>
          <button className="inline-flex items-center px-4 py-2 bg-primary text-white rounded-lg hover:bg-primary/90 transition-colors">
            <Search className="h-4 w-4 mr-2" />
            Search
          </button>
        </div>
      </motion.div>

      {/* Map Container */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.1 }}
        className="bg-white dark:bg-gray-800 rounded-lg overflow-hidden h-[600px] relative"
      >
        {/* Spline Map Transition */}
        <SplineMapTransition
          isVisible={showTransition}
          onTransitionComplete={() => setShowTransition(false)}
        />
        
        {/* Map Placeholder */}
        {!showTransition && (
          <div className="flex items-center justify-center h-full">
            <div className="text-center">
              <Map className="h-16 w-16 text-gray-400 mx-auto mb-4" />
              <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-2">
                Interactive Map Coming Soon
              </h3>
              <p className="text-gray-600 dark:text-gray-400 mb-4">
                This will show the interactive disaster monitoring map.
              </p>
              <button
                onClick={() => setShowTransition(true)}
                className="px-4 py-2 bg-primary text-white rounded-lg hover:bg-primary/90 transition-colors"
              >
                Show Transition Again
              </button>
            </div>
          </div>
        )}
      </motion.div>
    </div>
  )
}

export default MapPage