import React, { Suspense, useRef, useEffect, useState } from 'react'
import Spline from '@splinetool/react-spline'
import { motion, AnimatePresence } from 'framer-motion'
import { Application } from '@splinetool/runtime'

interface SplineMapTransitionProps {
  className?: string
  isVisible?: boolean
  onTransitionComplete?: () => void
}

export function SplineMapTransition({ 
  className = '', 
  isVisible = true,
  onTransitionComplete 
}: SplineMapTransitionProps) {
  const splineRef = useRef<Application>()
  const [isLoaded, setIsLoaded] = useState(false)

  const handleLoad = (spline: Application) => {
    splineRef.current = spline
    setIsLoaded(true)
    
    // Trigger transition animation after load
    setTimeout(() => {
      onTransitionComplete?.()
    }, 2000)
  }

  const triggerTransition = () => {
    if (splineRef.current) {
      // Trigger specific animation in Spline
      splineRef.current.emitEvent('mouseDown', 'Map Transition')
    }
  }

  useEffect(() => {
    if (isVisible && isLoaded) {
      triggerTransition()
    }
  }, [isVisible, isLoaded])

  return (
    <AnimatePresence>
      {isVisible && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          transition={{ duration: 0.5 }}
          className={`fixed inset-0 z-50 bg-black/80 backdrop-blur-sm ${className}`}
        >
          <div className="relative w-full h-full flex items-center justify-center">
            <Suspense fallback={<TransitionLoader />}>
              <div className="w-full max-w-4xl h-full max-h-[600px]">
                <Spline
                  scene="https://prod.spline.design/2d006c9e-5bc5-42cd-9eac-88e751a2774a/scene.splinecode"
                  onLoad={handleLoad}
                  className="w-full h-full"
                />
              </div>
            </Suspense>
            
            {/* Loading overlay */}
            {!isLoaded && (
              <div className="absolute inset-0 flex items-center justify-center bg-black/50">
                <div className="text-center">
                  <div className="w-12 h-12 border-3 border-primary/30 border-t-primary rounded-full animate-spin mb-4"></div>
                  <p className="text-white text-lg">Preparing map transition...</p>
                </div>
              </div>
            )}
            
            {/* Close button */}
            <button
              onClick={() => onTransitionComplete?.()}
              className="absolute top-6 right-6 w-10 h-10 bg-white/10 hover:bg-white/20 rounded-full backdrop-blur-md border border-white/20 flex items-center justify-center text-white transition-colors"
            >
              <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          </div>
        </motion.div>
      )}
    </AnimatePresence>
  )
}

function TransitionLoader() {
  return (
    <div className="flex flex-col items-center justify-center w-full h-full">
      <div className="relative">
        <div className="w-20 h-20 border-4 border-primary/20 rounded-full"></div>
        <div className="absolute inset-0 w-20 h-20 border-4 border-transparent border-t-primary rounded-full animate-spin"></div>
      </div>
      <p className="text-white/80 text-lg mt-6">Loading transition...</p>
    </div>
  )
}

export default SplineMapTransition