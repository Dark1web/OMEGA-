import React, { Suspense, useRef, useEffect } from 'react'
import Spline from '@splinetool/react-spline'
import { motion } from 'framer-motion'
import { Application } from '@splinetool/runtime'

interface SplineBackgroundProps {
  className?: string
  scene?: string
  interactive?: boolean
  autoplay?: boolean
}

export function SplineBackground({ 
  className = '',
  scene = "https://prod.spline.design/c2f21412-5018-4639-85a0-38ba713da1f5/scene.splinecode",
  interactive = false,
  autoplay = true
}: SplineBackgroundProps) {
  const splineRef = useRef<Application>()

  const handleLoad = (spline: Application) => {
    splineRef.current = spline
    
    if (!interactive) {
      // Disable mouse interactions for background scenes
      spline.setVariable('mouseInteraction', false)
    }
    
    if (autoplay) {
      // Start any animations
      spline.emitEvent('mouseDown', 'Start Animation')
    }
  }

  return (
    <div className={`absolute inset-0 overflow-hidden ${className}`}>
      <Suspense fallback={<BackgroundLoader />}>
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ duration: 2 }}
          className="w-full h-full"
        >
          <Spline
            scene={scene}
            onLoad={handleLoad}
            className="w-full h-full scale-110" // Slight scale to avoid edges
            style={{
              pointerEvents: interactive ? 'auto' : 'none'
            }}
          />
        </motion.div>
      </Suspense>
      
      {/* Gradient overlay for better text readability */}
      <div className="absolute inset-0 bg-gradient-to-b from-black/20 via-transparent to-black/40 pointer-events-none" />
    </div>
  )
}

function BackgroundLoader() {
  return (
    <div className="w-full h-full bg-gradient-to-br from-primary/10 via-blue-600/10 to-purple-600/10 animate-pulse">
      <div className="absolute inset-0 bg-[radial-gradient(circle_at_center,rgba(14,165,233,0.1)_0%,transparent_70%)]" />
    </div>
  )
}

// Preset configurations for different scenes
export const SplineScenes = {
  hero: "https://prod.spline.design/615b9422-9985-43f6-8593-d7d7bc3b0be1/scene.splinecode",
  mapTransition: "https://prod.spline.design/2d006c9e-5bc5-42cd-9eac-88e751a2774a/scene.splinecode",
  background: "https://prod.spline.design/c2f21412-5018-4639-85a0-38ba713da1f5/scene.splinecode"
}

export default SplineBackground