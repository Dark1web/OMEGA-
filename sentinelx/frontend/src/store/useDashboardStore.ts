import { create } from 'zustand'
import { apiClient, DashboardMetrics, AlertStats, SystemHealth, WebSocketClient } from '@/services/api'

interface DashboardState {
  // Data
  metrics: DashboardMetrics | null
  alertStats: AlertStats | null
  systemHealth: SystemHealth | null
  
  // Loading states
  loading: {
    metrics: boolean
    alertStats: boolean
    systemHealth: boolean
  }
  
  // Error states
  errors: {
    metrics: string | null
    alertStats: string | null
    systemHealth: string | null
  }
  
  // WebSocket
  wsClient: WebSocketClient | null
  isConnected: boolean
  
  // Actions
  fetchMetrics: () => Promise<void>
  fetchAlertStats: () => Promise<void>
  fetchSystemHealth: () => Promise<void>
  refreshAll: () => Promise<void>
  
  // WebSocket actions
  connectWebSocket: (userId: string) => void
  disconnectWebSocket: () => void
  
  // Utility actions
  clearErrors: () => void
  setError: (type: keyof DashboardState['errors'], error: string) => void
}

export const useDashboardStore = create<DashboardState>((set, get) => ({
  // Initial state
  metrics: null,
  alertStats: null,
  systemHealth: null,
  
  loading: {
    metrics: false,
    alertStats: false,
    systemHealth: false,
  },
  
  errors: {
    metrics: null,
    alertStats: null,
    systemHealth: null,
  },
  
  wsClient: null,
  isConnected: false,
  
  // Actions
  fetchMetrics: async () => {
    set(state => ({
      loading: { ...state.loading, metrics: true },
      errors: { ...state.errors, metrics: null }
    }))
    
    try {
      const response = await apiClient.getDashboardMetrics()
      
      if (response.error) {
        throw new Error(response.error)
      }
      
      set(state => ({
        metrics: response.data || null,
        loading: { ...state.loading, metrics: false }
      }))
    } catch (error) {
      const errorMessage = error instanceof Error ? error.message : 'Failed to fetch metrics'
      set(state => ({
        loading: { ...state.loading, metrics: false },
        errors: { ...state.errors, metrics: errorMessage }
      }))
    }
  },
  
  fetchAlertStats: async () => {
    set(state => ({
      loading: { ...state.loading, alertStats: true },
      errors: { ...state.errors, alertStats: null }
    }))
    
    try {
      const response = await apiClient.getAlertStats()
      
      if (response.error) {
        throw new Error(response.error)
      }
      
      set(state => ({
        alertStats: response.data || null,
        loading: { ...state.loading, alertStats: false }
      }))
    } catch (error) {
      const errorMessage = error instanceof Error ? error.message : 'Failed to fetch alert stats'
      set(state => ({
        loading: { ...state.loading, alertStats: false },
        errors: { ...state.errors, alertStats: errorMessage }
      }))
    }
  },
  
  fetchSystemHealth: async () => {
    set(state => ({
      loading: { ...state.loading, systemHealth: true },
      errors: { ...state.errors, systemHealth: null }
    }))
    
    try {
      const response = await apiClient.getSystemHealth()
      
      if (response.error) {
        throw new Error(response.error)
      }
      
      set(state => ({
        systemHealth: response.data || null,
        loading: { ...state.loading, systemHealth: false }
      }))
    } catch (error) {
      const errorMessage = error instanceof Error ? error.message : 'Failed to fetch system health'
      set(state => ({
        loading: { ...state.loading, systemHealth: false },
        errors: { ...state.errors, systemHealth: errorMessage }
      }))
    }
  },
  
  refreshAll: async () => {
    const { fetchMetrics, fetchAlertStats, fetchSystemHealth } = get()
    await Promise.all([
      fetchMetrics(),
      fetchAlertStats(),
      fetchSystemHealth()
    ])
  },
  
  connectWebSocket: (userId: string) => {
    const { wsClient } = get()
    
    // Disconnect existing connection
    if (wsClient) {
      wsClient.disconnect()
    }
    
    const newWsClient = new WebSocketClient(userId)
    
    newWsClient.connect(
      // onMessage
      (data) => {
        console.log('WebSocket message received:', data)
        
        // Handle different message types
        switch (data.type) {
          case 'alert_created':
          case 'alert_updated':
            // Refresh alert stats when alerts change
            get().fetchAlertStats()
            break
          case 'metrics_updated':
            // Refresh metrics when they change
            get().fetchMetrics()
            break
          case 'system_health_updated':
            // Refresh system health
            get().fetchSystemHealth()
            break
          default:
            console.log('Unknown WebSocket message type:', data.type)
        }
      },
      // onError
      (error) => {
        console.error('WebSocket error:', error)
        set({ isConnected: false })
      }
    )
    
    set({
      wsClient: newWsClient,
      isConnected: true
    })
  },
  
  disconnectWebSocket: () => {
    const { wsClient } = get()
    
    if (wsClient) {
      wsClient.disconnect()
    }
    
    set({
      wsClient: null,
      isConnected: false
    })
  },
  
  clearErrors: () => {
    set({
      errors: {
        metrics: null,
        alertStats: null,
        systemHealth: null,
      }
    })
  },
  
  setError: (type, error) => {
    set(state => ({
      errors: { ...state.errors, [type]: error }
    }))
  }
}))

// Auto-refresh data every 30 seconds
let refreshInterval: NodeJS.Timeout | null = null

export const startDashboardAutoRefresh = () => {
  if (refreshInterval) {
    clearInterval(refreshInterval)
  }
  
  refreshInterval = setInterval(() => {
    const { refreshAll } = useDashboardStore.getState()
    refreshAll()
  }, 30000) // 30 seconds
}

export const stopDashboardAutoRefresh = () => {
  if (refreshInterval) {
    clearInterval(refreshInterval)
    refreshInterval = null
  }
}