import { createClient } from '@supabase/supabase-js'

// Get environment variables with fallbacks
const supabaseUrl = (import.meta as any).env?.VITE_SUPABASE_URL || 'https://demo.supabase.co'
const supabaseAnonKey = (import.meta as any).env?.VITE_SUPABASE_ANON_KEY || 'demo-key'

// Check if we're using demo credentials
const isDemoMode = supabaseUrl === 'https://demo.supabase.co' || supabaseAnonKey === 'demo-key'

// Log configuration status for debugging
console.log('Supabase Configuration:', {
  url: supabaseUrl,
  isDemoMode,
  hasValidCredentials: !isDemoMode
})

if (isDemoMode) {
  console.warn('⚠️ Running in DEMO MODE. Authentication will not work properly.')
  console.warn('Please set up your Supabase credentials in a .env file:')
  console.warn('VITE_SUPABASE_URL=https://your-project-id.supabase.co')
  console.warn('VITE_SUPABASE_ANON_KEY=your-anon-key')
}

export const supabase = createClient(supabaseUrl, supabaseAnonKey, {
  auth: {
    autoRefreshToken: true,
    persistSession: true,
    detectSessionInUrl: true
  },
  realtime: {
    params: {
      eventsPerSecond: 10
    }
  }
})

// Database types
export interface User {
  id: string
  email: string
  phone?: string
  first_name?: string
  last_name?: string
  avatar_url?: string
  language: string
  gps_enabled: boolean
  is_verified: boolean
  is_active: boolean
  created_at: string
  updated_at: string
  last_login?: string
}

export interface UserPreferences {
  id: string
  user_id: string
  regions: string[]
  alert_types: string[]
  frequency: 'instant' | 'hourly' | 'daily'
  notification_channels: {
    email: boolean
    sms: boolean
    push: boolean
    telegram: boolean
  }
  emergency_contacts: Array<{
    name: string
    phone: string
    relationship: string
  }>
  created_at: string
  updated_at: string
}

export interface Alert {
  id: string
  type: string
  region: {
    name: string
    bounds: {
      northeast: { lat: number; lng: number }
      southwest: { lat: number; lng: number }
    }
    center: { lat: number; lng: number }
    radius: number
  }
  location?: string // PostGIS POINT
  severity: 'low' | 'medium' | 'high' | 'critical'
  message: Record<string, string> // Multi-language support
  confidence: number
  source: string
  metadata: Record<string, any>
  affected_areas: Array<{
    name: string
    polygon: Array<{ lat: number; lng: number }>
    estimated_population: number
    risk_level: string
  }>
  affected_radius: number
  created_at: string
  expires_at?: string
  is_active: boolean
  acknowledged_by: string[]
  created_by?: string
  priority: number
}

export interface Report {
  id: string
  user_id: string
  user_info: {
    name: string
    avatar: string
    reputation_score: number
  }
  type: string
  location: string // PostGIS POINT
  location_accuracy?: number
  address?: string
  description: string
  media: {
    images?: Array<{
      url: string
      caption: string
      metadata: {
        timestamp: string
        location: { lat: number; lng: number }
        device_info: string
      }
    }>
    videos?: Array<{
      url: string
      duration: number
      thumbnail: string
    }>
    audio_recording?: {
      url: string
      duration: number
      transcription: string
      language: string
    }
  }
  severity: 'low' | 'medium' | 'high' | 'critical'
  emergency_flag: boolean
  affected_radius: number
  verification: {
    status: 'pending' | 'verified' | 'disputed' | 'fake'
    confidence: number
    verified_by?: string
    verified_at?: string
    ml_score: number
    community_votes: {
      upvotes: number
      downvotes: number
      voters: string[]
    }
  }
  responses: Array<{
    user_id: string
    message: string
    timestamp: string
    is_official: boolean
  }>
  tags: string[]
  created_at: string
  updated_at: string
}

export interface UserLocation {
  id: string
  user_id: string
  location: string // PostGIS POINT
  accuracy?: number
  altitude?: number
  speed?: number
  heading?: number
  recorded_at: string
  is_emergency: boolean
  battery_level?: number
  network_type?: string
}

// Mock data for demo mode
const mockUser: User = {
  id: 'demo-user-id',
  email: 'demo@sentinelx.com',
  first_name: 'Demo',
  last_name: 'User',
  language: 'en',
  gps_enabled: true,
  is_verified: true,
  is_active: true,
  created_at: new Date().toISOString(),
  updated_at: new Date().toISOString()
}

const mockPreferences: UserPreferences = {
  id: 'demo-preferences-id',
  user_id: 'demo-user-id',
  regions: ['global'],
  alert_types: ['flood', 'earthquake', 'wildfire', 'storm'],
  frequency: 'instant',
  notification_channels: {
    email: true,
    sms: false,
    push: true,
    telegram: false
  },
  emergency_contacts: [],
  created_at: new Date().toISOString(),
  updated_at: new Date().toISOString()
}

// API functions with demo mode support
export const api = {
  // Authentication
  async signUp(email: string, password: string, userData: Partial<User>) {
    if (isDemoMode) {
      // In demo mode, simulate successful signup but warn about demo mode
      console.warn('Demo mode: Signup simulated. Set up real Supabase credentials for actual user registration.')
      return { 
        data: { user: mockUser }, 
        error: null 
      }
    }
    
    const { data, error } = await supabase.auth.signUp({
      email,
      password,
      options: {
        data: userData
      }
    })
    return { data, error }
  },

  async signIn(email: string, password: string) {
    if (isDemoMode) {
      // In demo mode, only allow specific demo credentials
      if (email === 'demo@sentinelx.com' && password === 'demo123') {
        return { 
          data: { user: mockUser }, 
          error: null 
        }
      } else {
        return { 
          data: null, 
          error: { 
            message: 'Demo mode: Use demo@sentinelx.com / demo123 or set up real Supabase credentials' 
          } 
        }
      }
    }
    
    const { data, error } = await supabase.auth.signInWithPassword({
      email,
      password
    })
    return { data, error }
  },

  async signOut() {
    if (isDemoMode) {
      return { error: null }
    }
    
    const { error } = await supabase.auth.signOut()
    return { error }
  },

  async getCurrentUser() {
    if (isDemoMode) {
      return { user: mockUser, error: null }
    }
    
    const { data: { user }, error } = await supabase.auth.getUser()
    return { user, error }
  },

  // User profile
  async getUserProfile(userId: string) {
    if (isDemoMode) {
      return { data: mockUser, error: null }
    }
    
    const { data, error } = await supabase
      .from('auth.users')
      .select('*')
      .eq('id', userId)
      .single()
    return { data, error }
  },

  async updateUserProfile(userId: string, updates: Partial<User>) {
    if (isDemoMode) {
      const updatedUser = { ...mockUser, ...updates }
      return { data: updatedUser, error: null }
    }
    
    const { data, error } = await supabase
      .from('auth.users')
      .update(updates)
      .eq('id', userId)
      .select()
      .single()
    return { data, error }
  },

  // User preferences
  async getUserPreferences(userId: string) {
    if (isDemoMode) {
      return { data: mockPreferences, error: null }
    }
    
    const { data, error } = await supabase
      .from('user_preferences')
      .select('*')
      .eq('user_id', userId)
      .single()
    return { data, error }
  },

  async updateUserPreferences(userId: string, preferences: Partial<UserPreferences>) {
    if (isDemoMode) {
      const updatedPreferences = { ...mockPreferences, ...preferences }
      return { data: updatedPreferences, error: null }
    }
    
    const { data, error } = await supabase
      .from('user_preferences')
      .update(preferences)
      .eq('user_id', userId)
      .select()
      .single()
    return { data, error }
  },

  // Alerts
  async getAlerts(filters?: {
    is_active?: boolean
    type?: string
    severity?: string
    limit?: number
  }) {
    if (isDemoMode) {
      // Return mock alerts
      const mockAlerts: Alert[] = [
        {
          id: '1',
          type: 'flood',
          region: {
            name: 'Mumbai',
            bounds: { northeast: { lat: 19.076, lng: 72.8777 }, southwest: { lat: 19.076, lng: 72.8777 } },
            center: { lat: 19.076, lng: 72.8777 },
            radius: 5000
          },
          severity: 'high',
          message: { en: 'Severe flooding detected in coastal areas' },
          confidence: 0.85,
          source: 'Weather Station',
          metadata: {},
          affected_areas: [],
          affected_radius: 5000,
          created_at: new Date().toISOString(),
          is_active: true,
          acknowledged_by: [],
          priority: 3
        }
      ]
      return { data: mockAlerts, error: null }
    }
    
    let query = supabase
      .from('alerts')
      .select('*')
      .order('created_at', { ascending: false })

    if (filters?.is_active !== undefined) {
      query = query.eq('is_active', filters.is_active)
    }
    if (filters?.type) {
      query = query.eq('type', filters.type)
    }
    if (filters?.severity) {
      query = query.eq('severity', filters.severity)
    }
    if (filters?.limit) {
      query = query.limit(filters.limit)
    }

    const { data, error } = await query
    return { data, error }
  },

  async createAlert(alert: Omit<Alert, 'id' | 'created_at'>) {
    if (isDemoMode) {
      const newAlert = { ...alert, id: Date.now().toString(), created_at: new Date().toISOString() }
      return { data: newAlert, error: null }
    }
    
    const { data, error } = await supabase
      .from('alerts')
      .insert(alert)
      .select()
      .single()
    return { data, error }
  },

  async acknowledgeAlert(alertId: string, userId: string) {
    if (isDemoMode) {
      return { data: { id: alertId, acknowledged_by: [userId] }, error: null }
    }
    
    const { data: alert, error: fetchError } = await supabase
      .from('alerts')
      .select('acknowledged_by')
      .eq('id', alertId)
      .single()

    if (fetchError) return { data: null, error: fetchError }

    const acknowledgedBy = alert.acknowledged_by || []
    if (!acknowledgedBy.includes(userId)) {
      acknowledgedBy.push(userId)
    }

    const { data, error } = await supabase
      .from('alerts')
      .update({ acknowledged_by: acknowledgedBy })
      .eq('id', alertId)
      .select()
      .single()

    return { data, error }
  },

  // Reports
  async getReports(filters?: {
    verified?: string
    type?: string
    user_id?: string
    limit?: number
  }) {
    if (isDemoMode) {
      const mockReports: Report[] = [
        {
          id: '1',
          user_id: 'demo-user-id',
          user_info: { name: 'Demo User', avatar: '', reputation_score: 100 },
          type: 'flood',
          location: 'POINT(72.8777 19.076)',
          description: 'Water level rising rapidly in downtown area',
          media: {},
          severity: 'high',
          emergency_flag: true,
          affected_radius: 1000,
          verification: {
            status: 'verified',
            confidence: 0.9,
            ml_score: 0.85,
            community_votes: { upvotes: 5, downvotes: 0, voters: [] }
          },
          responses: [],
          tags: ['flood', 'emergency'],
          created_at: new Date().toISOString(),
          updated_at: new Date().toISOString()
        }
      ]
      return { data: mockReports, error: null }
    }
    
    let query = supabase
      .from('reports')
      .select('*')
      .order('created_at', { ascending: false })

    if (filters?.verified) {
      query = query.eq('verification->status', filters.verified)
    }
    if (filters?.type) {
      query = query.eq('type', filters.type)
    }
    if (filters?.user_id) {
      query = query.eq('user_id', filters.user_id)
    }
    if (filters?.limit) {
      query = query.limit(filters.limit)
    }

    const { data, error } = await query
    return { data, error }
  },

  async createReport(report: Omit<Report, 'id' | 'created_at' | 'updated_at'>) {
    if (isDemoMode) {
      const newReport = { 
        ...report, 
        id: Date.now().toString(), 
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString()
      }
      return { data: newReport, error: null }
    }
    
    const { data, error } = await supabase
      .from('reports')
      .insert(report)
      .select()
      .single()
    return { data, error }
  },

  async updateReport(reportId: string, updates: Partial<Report>) {
    if (isDemoMode) {
      return { data: { id: reportId, ...updates }, error: null }
    }
    
    const { data, error } = await supabase
      .from('reports')
      .update(updates)
      .eq('id', reportId)
      .select()
      .single()
    return { data, error }
  },

  // User location
  async updateUserLocation(userId: string, location: Omit<UserLocation, 'id' | 'user_id' | 'recorded_at'>) {
    if (isDemoMode) {
      const newLocation = { 
        ...location, 
        id: Date.now().toString(), 
        user_id: userId,
        recorded_at: new Date().toISOString()
      }
      return { data: newLocation, error: null }
    }
    
    const { data, error } = await supabase
      .from('user_locations')
      .insert({
        ...location,
        user_id: userId
      })
      .select()
      .single()
    return { data, error }
  },

  async getUserLocation(userId: string) {
    if (isDemoMode) {
      const mockLocation: UserLocation = {
        id: '1',
        user_id: userId,
        location: 'POINT(72.8777 19.076)',
        accuracy: 10,
        recorded_at: new Date().toISOString(),
        is_emergency: false
      }
      return { data: mockLocation, error: null }
    }
    
    const { data, error } = await supabase
      .from('user_locations')
      .select('*')
      .eq('user_id', userId)
      .order('recorded_at', { ascending: false })
      .limit(1)
      .single()
    return { data, error }
  },

  // Real-time subscriptions
  subscribeToAlerts(callback: (payload: any) => void) {
    if (isDemoMode) {
      // Simulate real-time updates in demo mode
      const interval = setInterval(() => {
        callback({ newRecord: { id: Date.now().toString(), type: 'demo' } })
      }, 5000)
      return { unsubscribe: () => clearInterval(interval) }
    }
    
    return supabase
      .channel('alerts')
      .on('postgres_changes', {
        event: 'INSERT',
        schema: 'public',
        table: 'alerts'
      }, callback)
      .subscribe()
  },

  subscribeToReports(callback: (payload: any) => void) {
    if (isDemoMode) {
      // Simulate real-time updates in demo mode
      const interval = setInterval(() => {
        callback({ newRecord: { id: Date.now().toString(), type: 'demo' } })
      }, 10000)
      return { unsubscribe: () => clearInterval(interval) }
    }
    
    return supabase
      .channel('reports')
      .on('postgres_changes', {
        event: 'INSERT',
        schema: 'public',
        table: 'reports'
      }, callback)
      .subscribe()
  },

  subscribeToEmergencyComms(callback: (payload: any) => void) {
    if (isDemoMode) {
      // Simulate real-time updates in demo mode
      const interval = setInterval(() => {
        callback({ newRecord: { id: Date.now().toString(), type: 'demo' } })
      }, 15000)
      return { unsubscribe: () => clearInterval(interval) }
    }
    
    return supabase
      .channel('emergency_communications')
      .on('postgres_changes', {
        event: '*',
        schema: 'public',
        table: 'emergency_communications'
      }, callback)
      .subscribe()
  }
}

// Export demo mode status
export { isDemoMode }