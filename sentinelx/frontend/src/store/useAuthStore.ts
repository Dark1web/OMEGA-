import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import { supabase, User as CustomUser, UserPreferences } from '@/lib/supabase'
import { authApi, UserProfile, LoginRequest, RegisterRequest } from '@/services/authApi'
import type { AuthError, User as SupabaseUser } from '@supabase/supabase-js'

// Create a simple API wrapper for Supabase compatibility
const api = {
  signIn: async (email: string, password: string) => {
    const { data, error } = await supabase.auth.signInWithPassword({ email, password })
    return { data, error }
  },
  signUp: async (email: string, password: string, userData: Partial<CustomUser>) => {
    const { data, error } = await supabase.auth.signUp({ 
      email, 
      password,
      options: {
        data: userData
      }
    })
    return { data, error }
  },
  signOut: async () => {
    const { error } = await supabase.auth.signOut()
    return { error }
  },
  getCurrentUser: async () => {
    const { data: { user } } = await supabase.auth.getUser()
    return { user }
  },
  getUserProfile: async (userId: string) => {
    const { data, error } = await supabase
      .from('users')
      .select('*')
      .eq('id', userId)
      .single()
    return { data, error }
  },
  updateUserProfile: async (userId: string, updates: Partial<CustomUser>) => {
    const { data, error } = await supabase
      .from('users')
      .update(updates)
      .eq('id', userId)
      .select()
      .single()
    return { data, error }
  },
  getUserPreferences: async (userId: string) => {
    const { data, error } = await supabase
      .from('user_preferences')
      .select('*')
      .eq('user_id', userId)
      .single()
    return { data, error }
  },
  updateUserPreferences: async (userId: string, preferences: Partial<UserPreferences>) => {
    const { data, error } = await supabase
      .from('user_preferences')
      .update(preferences)
      .eq('user_id', userId)
      .select()
      .single()
    return { data, error }
  }
}

interface AuthState {
  user: SupabaseUser | null
  profile: CustomUser | null
  preferences: UserPreferences | null
  loading: boolean
  error: string | null
  
  // Actions
  signIn: (email: string, password: string) => Promise<{ success: boolean; error?: string }>
  signUp: (email: string, password: string, userData: Partial<CustomUser>) => Promise<{ success: boolean; error?: string }>
  signOut: () => Promise<void>
  updateProfile: (updates: Partial<CustomUser>) => Promise<{ success: boolean; error?: string }>
  updatePreferences: (preferences: Partial<UserPreferences>) => Promise<{ success: boolean; error?: string }>
  loadUserData: () => Promise<void>
  clearError: () => void
  initialize: () => Promise<void>
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set, get) => ({
      user: null,
      profile: null,
      preferences: null,
      loading: false,
      error: null,

      signIn: async (email: string, password: string) => {
        set({ loading: true, error: null })
        
        try {
          // Check if we're in demo mode
          const isDemoMode = (import.meta as any).env?.VITE_DEMO_MODE === 'true' || 
                           (import.meta as any).env?.VITE_SUPABASE_URL === 'https://demo.supabase.co'
          
          if (isDemoMode) {
            // Demo mode - create a mock user for any email/password
            const mockSupabaseUser = {
              id: 'demo-user-id',
              email: email,
              app_metadata: {},
              user_metadata: {
                first_name: email.split('@')[0],
                last_name: 'Demo User'
              },
              aud: 'authenticated',
              created_at: new Date().toISOString(),
              updated_at: new Date().toISOString()
            } as SupabaseUser

            // Simulate loading delay
            await new Promise(resolve => setTimeout(resolve, 1000))
            
            set({ user: mockSupabaseUser })
            set({ loading: false })
            return { success: true }
          }

          // Try backend API first
          const backendResponse = await authApi.login({ email, password })
          
          if (backendResponse.success && backendResponse.user) {
            // Create a mock Supabase user object for compatibility
            const mockSupabaseUser = {
              id: backendResponse.user.id,
              email: backendResponse.user.email,
              app_metadata: {},
              user_metadata: {
                first_name: backendResponse.user.first_name,
                last_name: backendResponse.user.last_name
              },
              aud: 'authenticated',
              created_at: new Date().toISOString(),
              updated_at: new Date().toISOString()
            } as SupabaseUser

            set({ user: mockSupabaseUser })
            await get().loadUserData()
            set({ loading: false })
            return { success: true }
          }

          // Fallback to Supabase
          const { data, error } = await api.signIn(email, password)
          
          if (error) {
            const errorMessage = backendResponse.error || error.message || 'Login failed. Please check your credentials.'
            set({ loading: false, error: errorMessage })
            return { success: false, error: errorMessage }
          }

          if (data.user) {
            set({ user: data.user })
            await get().loadUserData()
          }

          set({ loading: false })
          return { success: true }
        } catch (error) {
          const errorMessage = error instanceof Error ? error.message : 'An unexpected error occurred'
          set({ loading: false, error: errorMessage })
          return { success: false, error: errorMessage }
        }
      },

      signUp: async (email: string, password: string, userData: Partial<CustomUser>) => {
        set({ loading: true, error: null })
        
        try {
          // Check if we're in demo mode
          const isDemoMode = (import.meta as any).env?.VITE_DEMO_MODE === 'true' || 
                           (import.meta as any).env?.VITE_SUPABASE_URL === 'https://demo.supabase.co'
          
          if (isDemoMode) {
            // Demo mode - create a mock user for any email/password
            const mockSupabaseUser = {
              id: 'demo-user-id',
              email: email,
              app_metadata: {},
              user_metadata: {
                first_name: userData.first_name || email.split('@')[0],
                last_name: userData.last_name || 'Demo User'
              },
              aud: 'authenticated',
              created_at: new Date().toISOString(),
              updated_at: new Date().toISOString()
            } as SupabaseUser

            // Simulate loading delay
            await new Promise(resolve => setTimeout(resolve, 1000))
            
            set({ user: mockSupabaseUser })
            set({ loading: false })
            return { success: true }
          }

          // Try backend API first
          const registerData: RegisterRequest = {
            email,
            password,
            first_name: userData.first_name || '',
            last_name: userData.last_name || '',
            phone: userData.phone,
            language: userData.language || 'en',
            gps_enabled: userData.gps_enabled !== false
          }

          const backendResponse = await authApi.register(registerData)
          
          if (backendResponse.success && backendResponse.user) {
            // Create a mock Supabase user object for compatibility
            const mockSupabaseUser = {
              id: backendResponse.user.id,
              email: backendResponse.user.email,
              app_metadata: {},
              user_metadata: {
                first_name: backendResponse.user.first_name,
                last_name: backendResponse.user.last_name
              },
              aud: 'authenticated',
              created_at: new Date().toISOString(),
              updated_at: new Date().toISOString()
            } as SupabaseUser

            set({ user: mockSupabaseUser })
            await get().loadUserData()
            set({ loading: false })
            return { success: true }
          }

          // Fallback to Supabase
          const { data, error } = await api.signUp(email, password, userData)
          
          if (error) {
            const errorMessage = backendResponse.error || error.message || 'Registration failed'
            set({ loading: false, error: errorMessage })
            return { success: false, error: errorMessage }
          }

          if (data.user) {
            set({ user: data.user })
            await get().loadUserData()
          }

          set({ loading: false })
          return { success: true }
        } catch (error) {
          const errorMessage = error instanceof Error ? error.message : 'An unexpected error occurred'
          set({ loading: false, error: errorMessage })
          return { success: false, error: errorMessage }
        }
      },

      signOut: async () => {
        set({ loading: true })
        
        try {
          // Logout from backend API
          await authApi.logout()
          
          // Also logout from Supabase if needed
          await api.signOut()
          
          set({ 
            user: null, 
            profile: null, 
            preferences: null, 
            loading: false, 
            error: null 
          })
        } catch (error) {
          set({ loading: false })
        }
      },

      updateProfile: async (updates: Partial<CustomUser>) => {
        const { user } = get()
        if (!user) return { success: false, error: 'Not authenticated' }

        set({ loading: true, error: null })
        
        try {
          const { data, error } = await api.updateUserProfile(user.id, updates)
          
          if (error) {
            set({ loading: false, error: error.message })
            return { success: false, error: error.message }
          }

          if (data) {
            set({ profile: data })
          }

          set({ loading: false })
          return { success: true }
        } catch (error) {
          const errorMessage = error instanceof Error ? error.message : 'An unexpected error occurred'
          set({ loading: false, error: errorMessage })
          return { success: false, error: errorMessage }
        }
      },

      updatePreferences: async (preferences: Partial<UserPreferences>) => {
        const { user } = get()
        if (!user) return { success: false, error: 'Not authenticated' }

        set({ loading: true, error: null })
        
        try {
          const { data, error } = await api.updateUserPreferences(user.id, preferences)
          
          if (error) {
            set({ loading: false, error: error.message })
            return { success: false, error: error.message }
          }

          if (data) {
            set({ preferences: data })
          }

          set({ loading: false })
          return { success: true }
        } catch (error) {
          const errorMessage = error instanceof Error ? error.message : 'An unexpected error occurred'
          set({ loading: false, error: errorMessage })
          return { success: false, error: errorMessage }
        }
      },

      loadUserData: async () => {
        const { user } = get()
        if (!user) return

        try {
          // Load profile
          const { data: profile } = await api.getUserProfile(user.id)
          if (profile) {
            set({ profile })
          }

          // Load preferences
          const { data: preferences } = await api.getUserPreferences(user.id)
          if (preferences) {
            set({ preferences })
          }
        } catch (error) {
          console.error('Failed to load user data:', error)
        }
      },

      clearError: () => set({ error: null }),

      initialize: async () => {
        set({ loading: true })
        
        try {
          // Try to get user from backend API first
          const backendUser = await authApi.getCurrentUser()
          
          if (backendUser) {
            // Create a mock Supabase user object for compatibility
            const mockSupabaseUser = {
              id: backendUser.id,
              email: backendUser.email,
              app_metadata: {},
              user_metadata: {
                first_name: backendUser.first_name,
                last_name: backendUser.last_name
              },
              aud: 'authenticated',
              created_at: backendUser.created_at,
              updated_at: backendUser.updated_at
            } as SupabaseUser

            set({ user: mockSupabaseUser })
            await get().loadUserData()
          } else {
            // Fallback to Supabase
            const { user } = await api.getCurrentUser()
            
            if (user) {
              set({ user })
              await get().loadUserData()
            }
          }
        } catch (error) {
          console.error('Failed to initialize auth:', error)
        } finally {
          set({ loading: false })
        }
      }
    }),
    {
      name: 'sentinelx-auth',
      partialize: (state) => ({
        user: state.user,
        profile: state.profile,
        preferences: state.preferences
      })
    }
  )
)

// Initialize auth state on app start
supabase.auth.onAuthStateChange(async (event, session) => {
  const { initialize } = useAuthStore.getState()
  
  if (event === 'SIGNED_IN' && session?.user) {
    useAuthStore.setState({ user: session.user })
    await useAuthStore.getState().loadUserData()
  } else if (event === 'SIGNED_OUT') {
    useAuthStore.setState({ 
      user: null, 
      profile: null, 
      preferences: null 
    })
  }
})