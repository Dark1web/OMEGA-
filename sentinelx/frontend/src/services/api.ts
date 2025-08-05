/**
 * SentinelX API Service
 * Handles all communication with the FastAPI backend
 */

import { supabase } from '@/lib/supabase'

// API Configuration
const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'
const API_VERSION = '/api/v1'

// Types
export interface ApiResponse<T> {
  data?: T
  error?: string
  message?: string
}

export interface DashboardMetrics {
  total_users: number
  active_users_24h: number
  total_reports: number
  verified_reports: number
  active_alerts: number
  critical_alerts: number
  weather_stations: number
  ml_predictions_today: number
  system_health: {
    api: string
    database: string
    ml_models: string
    external_apis: string
  }
}

export interface AlertStats {
  total_alerts: number
  active_alerts: number
  resolved_alerts: number
  by_type: Record<string, number>
  by_severity: Record<string, number>
  weekly_trend: Array<{
    date: string
    alerts: number
    resolved: number
  }>
}

export interface Alert {
  id: string
  type: string
  severity: 'low' | 'medium' | 'high' | 'critical'
  message: string
  location_lat: number
  location_lng: number
  affected_radius: number
  confidence: number
  source: string
  is_active: boolean
  created_at: string
  expires_at?: string
  metadata?: Record<string, any>
  acknowledged_count: number
  affected_users_estimate: number
}

export interface Report {
  id: string
  user_id: string
  type: string
  description: string
  location_lat: number
  location_lng: number
  severity: string
  status: string
  confidence_score: number
  created_at: string
  media_urls?: string[]
  verification_status: 'pending' | 'verified' | 'disputed' | 'fake'
}

export interface SystemHealth {
  status: 'healthy' | 'degraded' | 'down'
  uptime: number
  version: string
  components: {
    database: string
    cache: string
    ml_models: string
    external_apis: string
  }
}

// API Client Class
class ApiClient {
  private baseUrl: string
  private headers: HeadersInit

  constructor() {
    this.baseUrl = `${API_BASE_URL}${API_VERSION}`
    this.headers = {
      'Content-Type': 'application/json',
    }
  }

  private async getAuthToken(): Promise<string | null> {
    const { data: { session } } = await supabase.auth.getSession()
    return session?.access_token || null
  }

  private async request<T>(
    endpoint: string,
    options: RequestInit = {}
  ): Promise<ApiResponse<T>> {
    try {
      const token = await this.getAuthToken()
      const headers = { ...this.headers }
      
      if (token) {
        headers['Authorization'] = `Bearer ${token}`
      }

      const response = await fetch(`${this.baseUrl}${endpoint}`, {
        ...options,
        headers: { ...headers, ...options.headers },
      })

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}))
        throw new Error(errorData.message || `HTTP ${response.status}: ${response.statusText}`)
      }

      const data = await response.json()
      return { data }
    } catch (error) {
      console.error(`API Error [${endpoint}]:`, error)
      return { 
        error: error instanceof Error ? error.message : 'Unknown error occurred' 
      }
    }
  }

  // Dashboard APIs
  async getDashboardMetrics(): Promise<ApiResponse<DashboardMetrics>> {
    return this.request<DashboardMetrics>('/dashboard/metrics')
  }

  async getSystemHealth(): Promise<ApiResponse<SystemHealth>> {
    return this.request<SystemHealth>('/dashboard/system-health')
  }

  // Alerts APIs
  async getAlerts(params?: {
    lat?: number
    lng?: number
    radius?: number
    types?: string[]
    severity?: string[]
    active_only?: boolean
    limit?: number
  }): Promise<ApiResponse<Alert[]>> {
    const searchParams = new URLSearchParams()
    
    if (params) {
      Object.entries(params).forEach(([key, value]) => {
        if (value !== undefined) {
          if (Array.isArray(value)) {
            value.forEach(v => searchParams.append(key, v.toString()))
          } else {
            searchParams.append(key, value.toString())
          }
        }
      })
    }

    const queryString = searchParams.toString()
    const endpoint = `/alerts${queryString ? `?${queryString}` : ''}`
    
    return this.request<Alert[]>(endpoint)
  }

  async getAlertStats(): Promise<ApiResponse<AlertStats>> {
    return this.request<AlertStats>('/alerts/stats')
  }

  async createAlert(alertData: {
    type: string
    severity: string
    message: string
    location_lat: number
    location_lng: number
    affected_radius: number
    confidence: number
    source: string
    expires_at?: string
    metadata?: Record<string, any>
  }): Promise<ApiResponse<Alert>> {
    return this.request<Alert>('/alerts', {
      method: 'POST',
      body: JSON.stringify(alertData),
    })
  }

  async acknowledgeAlert(alertId: string): Promise<ApiResponse<{ success: boolean }>> {
    return this.request<{ success: boolean }>(`/alerts/${alertId}/acknowledge`, {
      method: 'POST',
    })
  }

  // Reports APIs
  async getReports(params?: {
    status?: string
    type?: string
    user_id?: string
    lat?: number
    lng?: number
    radius?: number
    limit?: number
  }): Promise<ApiResponse<Report[]>> {
    const searchParams = new URLSearchParams()
    
    if (params) {
      Object.entries(params).forEach(([key, value]) => {
        if (value !== undefined) {
          searchParams.append(key, value.toString())
        }
      })
    }

    const queryString = searchParams.toString()
    const endpoint = `/reports${queryString ? `?${queryString}` : ''}`
    
    return this.request<Report[]>(endpoint)
  }

  async createReport(reportData: {
    type: string
    description: string
    location_lat: number
    location_lng: number
    severity: string
    media_urls?: string[]
    metadata?: Record<string, any>
  }): Promise<ApiResponse<Report>> {
    return this.request<Report>('/reports', {
      method: 'POST',
      body: JSON.stringify(reportData),
    })
  }

  async verifyReport(reportId: string, status: 'verified' | 'disputed' | 'fake'): Promise<ApiResponse<Report>> {
    return this.request<Report>(`/reports/${reportId}/verify`, {
      method: 'PATCH',
      body: JSON.stringify({ verification_status: status }),
    })
  }

  // Weather APIs
  async getCurrentWeather(lat: number, lng: number): Promise<ApiResponse<any>> {
    return this.request<any>(`/weather/current?lat=${lat}&lng=${lng}`)
  }

  async getWeatherForecast(lat: number, lng: number, days: number = 7): Promise<ApiResponse<any>> {
    return this.request<any>(`/weather/forecast?lat=${lat}&lng=${lng}&days=${days}`)
  }

  // ML APIs
  async predictDisasterRisk(weatherData: {
    temperature: number
    humidity: number
    pressure: number
    wind_speed: number
    precipitation: number
    location_lat: number
    location_lng: number
  }): Promise<ApiResponse<any>> {
    return this.request<any>('/ml/predict-disaster', {
      method: 'POST',
      body: JSON.stringify(weatherData),
    })
  }

  async analyzeNewsCredibility(newsData: {
    title: string
    content: string
    source: string
    url: string
  }): Promise<ApiResponse<any>> {
    return this.request<any>('/ml/analyze-news', {
      method: 'POST',
      body: JSON.stringify(newsData),
    })
  }

  // Location APIs
  async reverseGeocode(lat: number, lng: number): Promise<ApiResponse<any>> {
    return this.request<any>(`/location/reverse-geocode?lat=${lat}&lng=${lng}`)
  }

  async searchLocation(query: string): Promise<ApiResponse<any>> {
    return this.request<any>(`/location/search?q=${encodeURIComponent(query)}`)
  }

  // News APIs
  async getNews(params?: {
    location?: string
    disaster_type?: string
    limit?: number
    verified_only?: boolean
  }): Promise<ApiResponse<any[]>> {
    const searchParams = new URLSearchParams()
    
    if (params) {
      Object.entries(params).forEach(([key, value]) => {
        if (value !== undefined) {
          searchParams.append(key, value.toString())
        }
      })
    }

    const queryString = searchParams.toString()
    const endpoint = `/news${queryString ? `?${queryString}` : ''}`
    
    return this.request<any[]>(endpoint)
  }

  // Notifications APIs
  async sendNotification(notificationData: {
    user_ids: string[]
    title: string
    message: string
    type: string
    priority: 'low' | 'medium' | 'high' | 'critical'
    channels: string[]
    metadata?: Record<string, any>
  }): Promise<ApiResponse<{ success: boolean }>> {
    return this.request<{ success: boolean }>('/notifications/send', {
      method: 'POST',
      body: JSON.stringify(notificationData),
    })
  }

  // User Management APIs
  async getUserProfile(userId: string): Promise<ApiResponse<any>> {
    return this.request<any>(`/users/${userId}`)
  }

  async updateUserProfile(userId: string, updates: Record<string, any>): Promise<ApiResponse<any>> {
    return this.request<any>(`/users/${userId}`, {
      method: 'PATCH',
      body: JSON.stringify(updates),
    })
  }
}

// Create and export API client instance
export const apiClient = new ApiClient()

// WebSocket connection for real-time updates
export class WebSocketClient {
  private ws: WebSocket | null = null
  private clientId: string
  private reconnectAttempts = 0
  private maxReconnectAttempts = 5
  private reconnectDelay = 1000

  constructor(clientId: string) {
    this.clientId = clientId
  }

  connect(onMessage?: (data: any) => void, onError?: (error: Event) => void): void {
    try {
      const wsUrl = `ws://localhost:8000/ws/${this.clientId}`
      this.ws = new WebSocket(wsUrl)

      this.ws.onopen = () => {
        console.log('WebSocket connected')
        this.reconnectAttempts = 0
      }

      this.ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data)
          onMessage?.(data)
        } catch (error) {
          console.error('Failed to parse WebSocket message:', error)
        }
      }

      this.ws.onclose = () => {
        console.log('WebSocket disconnected')
        this.attemptReconnect(onMessage, onError)
      }

      this.ws.onerror = (error) => {
        console.error('WebSocket error:', error)
        onError?.(error)
      }
    } catch (error) {
      console.error('Failed to connect WebSocket:', error)
      onError?.(error as Event)
    }
  }

  private attemptReconnect(onMessage?: (data: any) => void, onError?: (error: Event) => void): void {
    if (this.reconnectAttempts < this.maxReconnectAttempts) {
      this.reconnectAttempts++
      console.log(`Attempting to reconnect WebSocket (${this.reconnectAttempts}/${this.maxReconnectAttempts})`)
      
      setTimeout(() => {
        this.connect(onMessage, onError)
      }, this.reconnectDelay * this.reconnectAttempts)
    } else {
      console.error('Max WebSocket reconnection attempts reached')
    }
  }

  disconnect(): void {
    if (this.ws) {
      this.ws.close()
      this.ws = null
    }
  }

  send(data: any): void {
    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify(data))
    } else {
      console.warn('WebSocket is not connected')
    }
  }
}

export default apiClient