import React, { Suspense, useRef, useEffect } from 'react'
import Spline from '@splinetool/react-spline'
import { motion } from 'framer-motion'
import { Application } from '@splinetool/runtime'

interface SplineHeroProps {
  className?: string
  onLoad?: (spline: Application) => void
}

export function SplineHero({ className = '', onLoad }: SplineHeroProps) {
  const splineRef = useRef<Application>()

  const handleLoad = (spline: Application) => {
    splineRef.current = spline
    onLoad?.(spline)
  }

  return (
    <div className={`relative w-full h-full ${className}`}>
      <Suspense fallback={<SplineLoader />}>
        <motion.div
          initial={{ opacity: 0, scale: 0.8 }}
          animate={{ opacity: 1, scale: 1 }}
          transition={{ duration: 1, ease: "easeOut" }}
          className="w-full h-full"
        >
          <Spline
            scene="https://prod.spline.design/615b9422-9985-43f6-8593-d7d7bc3b0be1/scene.splinecode"
            onLoad={handleLoad}
            className="w-full h-full"
          />
        </motion.div>
      </Suspense>
      
      {/* Overlay content */}
      <div className="absolute inset-0 pointer-events-none">
        <div className="flex flex-col items-center justify-center h-full text-center">
          <motion.div
            initial={{ opacity: 0, y: 30 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.8, delay: 0.5 }}
            className="max-w-4xl mx-auto px-6"
          >
            <h1 className="text-4xl md:text-6xl lg:text-7xl font-bold text-white mb-6 text-glow">
              <span className="text-gradient">SentinelX</span>
            </h1>
            <p className="text-lg md:text-xl lg:text-2xl text-white/90 mb-8 font-light">
              AI-Driven Multi-Hazard Risk Detection & Misinformation Defense Platform
            </p>
            <div className="flex flex-col sm:flex-row gap-4 justify-center pointer-events-auto">
              <motion.button
                whileHover={{ scale: 1.05 }}
                whileTap={{ scale: 0.95 }}
                className="px-8 py-3 bg-primary text-white rounded-lg font-semibold hover:bg-primary/90 transition-colors shadow-lg hover:shadow-xl"
              >
                Get Started
              </motion.button>
              <motion.button
                whileHover={{ scale: 1.05 }}
                whileTap={{ scale: 0.95 }}
                className="px-8 py-3 bg-white/10 text-white rounded-lg font-semibold backdrop-blur-md border border-white/20 hover:bg-white/20 transition-colors"
              >
                Learn More
              </motion.button>
            </div>
          </motion.div>
        </div>
      </div>
    </div>
  )
}

function SplineLoader() {
  return (
    <div className="spline-loading">
      <div className="flex flex-col items-center justify-center space-y-4">
        <div className="w-16 h-16 border-4 border-primary/30 border-t-primary rounded-full animate-spin"></div>
        <p className="text-white/70 text-lg">Loading 3D Experience...</p>
      </div>
    </div>
  )
}

export default SplineHero