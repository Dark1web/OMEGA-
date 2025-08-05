import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import { Alert, Report, api } from '@/lib/supabase'

interface AppState {
  // UI State
  sidebarOpen: boolean
  theme: 'light' | 'dark' | 'system'
  notifications: Array<{
    id: string
    type: 'success' | 'error' | 'warning' | 'info'
    title: string
    message: string
    timestamp: Date
    read: boolean
  }>
  
  // Data State
  alerts: Alert[]
  reports: Report[]
  alertsLoading: boolean
  reportsLoading: boolean
  
  // Map State
  mapCenter: [number, number]
  mapZoom: number
  selectedAlert: Alert | null
  selectedReport: Report | null
  
  // Real-time State
  isConnected: boolean
  lastUpdate: Date | null
  
  // Actions
  setSidebarOpen: (open: boolean) => void
  setTheme: (theme: 'light' | 'dark' | 'system') => void
  addNotification: (notification: Omit<AppState['notifications'][0], 'id' | 'timestamp' | 'read'>) => void
  markNotificationRead: (id: string) => void
  clearNotifications: () => void
  
  // Data Actions
  loadAlerts: (filters?: Parameters<typeof api.getAlerts>[0]) => Promise<void>
  loadReports: (filters?: Parameters<typeof api.getReports>[0]) => Promise<void>
  acknowledgeAlert: (alertId: string) => Promise<void>
  
  // Map Actions
  setMapCenter: (center: [number, number]) => void
  setMapZoom: (zoom: number) => void
  selectAlert: (alert: Alert | null) => void
  selectReport: (report: Report | null) => void
  
  // Real-time Actions
  setConnected: (connected: boolean) => void
  updateLastUpdate: () => void
}

export const useAppStore = create<AppState>()(
  persist(
    (set, get) => ({
      // UI State
      sidebarOpen: true,
      theme: 'system',
      notifications: [],
      
      // Data State
      alerts: [],
      reports: [],
      alertsLoading: false,
      reportsLoading: false,
      
      // Map State
      mapCenter: [40.7128, -74.0060], // New York City default
      mapZoom: 10,
      selectedAlert: null,
      selectedReport: null,
      
      // Real-time State
      isConnected: false,
      lastUpdate: null,
      
      // Actions
      setSidebarOpen: (open) => set({ sidebarOpen: open }),
      
      setTheme: (theme) => {
        set({ theme })
        
        // Apply theme to document
        const root = document.documentElement
        if (theme === 'dark') {
          root.classList.add('dark')
        } else if (theme === 'light') {
          root.classList.remove('dark')
        } else {
          // System theme
          const isDark = window.matchMedia('(prefers-color-scheme: dark)').matches
          if (isDark) {
            root.classList.add('dark')
          } else {
            root.classList.remove('dark')
          }
        }
      },
      
      addNotification: (notification) => {
        const id = Math.random().toString(36).substr(2, 9)
        const newNotification = {
          ...notification,
          id,
          timestamp: new Date(),
          read: false
        }
        
        set((state) => ({
          notifications: [newNotification, ...state.notifications].slice(0, 50) // Keep only last 50
        }))
      },
      
      markNotificationRead: (id) => {
        set((state) => ({
          notifications: state.notifications.map(n => 
            n.id === id ? { ...n, read: true } : n
          )
        }))
      },
      
      clearNotifications: () => set({ notifications: [] }),
      
      // Data Actions
      loadAlerts: async (filters) => {
        set({ alertsLoading: true })
        
        try {
          const { data, error } = await api.getAlerts(filters)
          
          if (error) {
            get().addNotification({
              type: 'error',
              title: 'Failed to load alerts',
              message: error.message
            })
          } else if (data) {
            set({ alerts: data })
          }
        } catch (error) {
          get().addNotification({
            type: 'error',
            title: 'Failed to load alerts',
            message: error instanceof Error ? error.message : 'Unknown error'
          })
        } finally {
          set({ alertsLoading: false })
        }
      },
      
      loadReports: async (filters) => {
        set({ reportsLoading: true })
        
        try {
          const { data, error } = await api.getReports(filters)
          
          if (error) {
            get().addNotification({
              type: 'error',
              title: 'Failed to load reports',
              message: error.message
            })
          } else if (data) {
            set({ reports: data })
          }
        } catch (error) {
          get().addNotification({
            type: 'error',
            title: 'Failed to load reports',
            message: error instanceof Error ? error.message : 'Unknown error'
          })
        } finally {
          set({ reportsLoading: false })
        }
      },
      
      acknowledgeAlert: async (alertId) => {
        try {
          // This would need the current user ID - we'll get it from auth store
          const { data, error } = await api.acknowledgeAlert(alertId, 'current-user-id')
          
          if (error) {
            get().addNotification({
              type: 'error',
              title: 'Failed to acknowledge alert',
              message: error.message
            })
          } else if (data) {
            // Update the alert in the store
            set((state) => ({
              alerts: state.alerts.map(alert => 
                alert.id === alertId ? data : alert
              )
            }))
            
            get().addNotification({
              type: 'success',
              title: 'Alert acknowledged',
              message: 'You have acknowledged this alert'
            })
          }
        } catch (error) {
          get().addNotification({
            type: 'error',
            title: 'Failed to acknowledge alert',
            message: error instanceof Error ? error.message : 'Unknown error'
          })
        }
      },
      
      // Map Actions
      setMapCenter: (center) => set({ mapCenter: center }),
      setMapZoom: (zoom) => set({ mapZoom: zoom }),
      selectAlert: (alert) => set({ selectedAlert: alert, selectedReport: null }),
      selectReport: (report) => set({ selectedReport: report, selectedAlert: null }),
      
      // Real-time Actions
      setConnected: (connected) => set({ isConnected: connected }),
      updateLastUpdate: () => set({ lastUpdate: new Date() })
    }),
    {
      name: 'sentinelx-app',
      partialize: (state) => ({
        sidebarOpen: state.sidebarOpen,
        theme: state.theme,
        mapCenter: state.mapCenter,
        mapZoom: state.mapZoom
      })
    }
  )
)

// Initialize theme on app start
const { theme, setTheme } = useAppStore.getState()
setTheme(theme)

// Listen for system theme changes
window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change', (e) => {
  const { theme, setTheme } = useAppStore.getState()
  if (theme === 'system') {
    setTheme('system') // This will trigger the theme application logic
  }
})