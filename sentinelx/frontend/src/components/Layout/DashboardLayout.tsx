import React, { useState, useEffect } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { useAuthStore } from '@/store/useAuthStore'
import { useAppStore } from '@/store/useAppStore'
import { Sidebar } from './Sidebar'
import { Header } from './Header'
import { MobileMenu } from './MobileMenu'
import { NotificationPanel } from './NotificationPanel'
import { SplineBackground } from '@/components/Spline/SplineBackground'

interface DashboardLayoutProps {
  children: React.ReactNode
  showSplineBackground?: boolean
}

export function DashboardLayout({ children, showSplineBackground = false }: DashboardLayoutProps) {
  const { user, loading } = useAuthStore()
  const { sidebarOpen, setSidebarOpen } = useAppStore()
  const [isMobile, setIsMobile] = useState(false)

  useEffect(() => {
    const checkMobile = () => {
      setIsMobile(window.innerWidth < 768)
      if (window.innerWidth < 768) {
        setSidebarOpen(false)
      }
    }

    checkMobile()
    window.addEventListener('resize', checkMobile)
    return () => window.removeEventListener('resize', checkMobile)
  }, [setSidebarOpen])

  if (loading) {
    return <DashboardLoader />
  }

  if (!user) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-primary/10 to-blue-600/10">
        <div className="text-center">
          <h2 className="text-2xl font-bold text-gray-900 dark:text-white mb-4">
            Please sign in to continue
          </h2>
          <p className="text-gray-600 dark:text-gray-400">
            You need to be authenticated to access the dashboard
          </p>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-background relative overflow-hidden">
      {/* Spline Background */}
      {showSplineBackground && (
        <SplineBackground 
          className="fixed inset-0 z-0" 
          interactive={false}
          autoplay={true}
        />
      )}
      
      {/* Main Layout */}
      <div className="relative z-10 min-h-screen flex">
        {/* Sidebar */}
        <AnimatePresence mode="wait">
          {sidebarOpen && (
            <>
              {/* Desktop Sidebar */}
              {!isMobile && (
                <motion.div
                  initial={{ x: -280 }}
                  animate={{ x: 0 }}
                  exit={{ x: -280 }}
                  transition={{ type: "spring", damping: 30, stiffness: 300 }}
                  className="hidden md:block"
                >
                  <Sidebar />
                </motion.div>
              )}
              
              {/* Mobile Sidebar Overlay */}
              {isMobile && (
                <motion.div
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  exit={{ opacity: 0 }}
                  className="fixed inset-0 z-50 md:hidden"
                >
                  <div 
                    className="absolute inset-0 bg-black/50 backdrop-blur-sm"
                    onClick={() => setSidebarOpen(false)}
                  />
                  <motion.div
                    initial={{ x: -280 }}
                    animate={{ x: 0 }}
                    exit={{ x: -280 }}
                    transition={{ type: "spring", damping: 30, stiffness: 300 }}
                    className="relative"
                  >
                    <MobileMenu />
                  </motion.div>
                </motion.div>
              )}
            </>
          )}
        </AnimatePresence>

        {/* Main Content */}
        <div className="flex-1 flex flex-col min-h-screen">
          {/* Header */}
          <Header />
          
          {/* Content */}
          <main className="flex-1 overflow-auto custom-scrollbar">
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.5 }}
              className="p-6"
            >
              {children}
            </motion.div>
          </main>
        </div>
      </div>

      {/* Notification Panel */}
      <NotificationPanel />
      
      {/* Global Loading Overlay */}
      <AnimatePresence>
        {loading && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 z-[100] bg-black/50 backdrop-blur-sm flex items-center justify-center"
          >
            <div className="bg-white dark:bg-gray-800 rounded-lg p-6 shadow-xl">
              <div className="flex items-center space-x-3">
                <div className="w-6 h-6 border-2 border-primary/30 border-t-primary rounded-full animate-spin" />
                <span className="text-gray-900 dark:text-white">Loading...</span>
              </div>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  )
}

function DashboardLoader() {
  return (
    <div className="min-h-screen bg-background flex items-center justify-center">
      <div className="text-center">
        <motion.div
          animate={{ rotate: 360 }}
          transition={{ duration: 1, repeat: Infinity, ease: "linear" }}
          className="w-12 h-12 border-3 border-primary/30 border-t-primary rounded-full mx-auto mb-4"
        />
        <h2 className="text-xl font-semibold text-foreground mb-2">
          Loading SentinelX
        </h2>
        <p className="text-muted-foreground">
          Initializing dashboard...
        </p>
      </div>
    </div>
  )
}

export default DashboardLayout