/**
 * Authentication API Service
 * Handles authentication with the FastAPI backend
 */

// API Configuration
const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'
const API_VERSION = '/api/v1'

export interface LoginRequest {
  email: string
  password: string
  remember_me?: boolean
}

export interface RegisterRequest {
  email: string
  password: string
  first_name: string
  last_name: string
  phone?: string
  language?: string
  gps_enabled?: boolean
}

export interface AuthResponse {
  success: boolean
  user?: {
    id: string
    email: string
    first_name?: string
    last_name?: string
    is_verified: boolean
    is_active: boolean
  }
  access_token?: string
  token_type?: string
  error?: string
  message?: string
}

export interface UserProfile {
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

class AuthApiClient {
  private baseUrl: string
  private token: string | null = null

  constructor() {
    this.baseUrl = `${API_BASE_URL}${API_VERSION}`
    // Load token from localStorage
    this.token = localStorage.getItem('sentinelx_token')
  }

  private async request<T>(
    endpoint: string,
    options: RequestInit = {}
  ): Promise<T> {
    const headers: HeadersInit = {
      'Content-Type': 'application/json',
      ...options.headers,
    }

    if (this.token) {
      headers['Authorization'] = `Bearer ${this.token}`
    }

    const response = await fetch(`${this.baseUrl}${endpoint}`, {
      ...options,
      headers,
    })

    if (!response.ok) {
      const errorData = await response.json().catch(() => ({}))
      throw new Error(errorData.detail || errorData.message || `HTTP ${response.status}`)
    }

    return response.json()
  }

  setToken(token: string | null) {
    this.token = token
    if (token) {
      localStorage.setItem('sentinelx_token', token)
    } else {
      localStorage.removeItem('sentinelx_token')
    }
  }

  getToken(): string | null {
    return this.token || localStorage.getItem('sentinelx_token')
  }

  async login(credentials: LoginRequest): Promise<AuthResponse> {
    try {
      const response = await this.request<AuthResponse>('/auth/login', {
        method: 'POST',
        body: JSON.stringify(credentials),
      })

      if (response.access_token) {
        this.setToken(response.access_token)
      }

      return response
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Login failed'
      }
    }
  }

  async register(userData: RegisterRequest): Promise<AuthResponse> {
    try {
      const response = await this.request<AuthResponse>('/auth/register', {
        method: 'POST',
        body: JSON.stringify(userData),
      })

      if (response.access_token) {
        this.setToken(response.access_token)
      }

      return response
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Registration failed'
      }
    }
  }

  async logout(): Promise<void> {
    try {
      await this.request('/auth/logout', {
        method: 'POST',
      })
    } catch (error) {
      console.warn('Logout request failed:', error)
    } finally {
      this.setToken(null)
    }
  }

  async getCurrentUser(): Promise<UserProfile | null> {
    try {
      if (!this.token) {
        return null
      }

      const response = await this.request<{ user: UserProfile }>('/auth/me')
      return response.user
    } catch (error) {
      console.error('Get current user failed:', error)
      // Clear invalid token
      this.setToken(null)
      return null
    }
  }

  async refreshToken(): Promise<boolean> {
    try {
      const response = await this.request<{ access_token: string }>('/auth/refresh', {
        method: 'POST',
      })

      if (response.access_token) {
        this.setToken(response.access_token)
        return true
      }

      return false
    } catch (error) {
      console.error('Token refresh failed:', error)
      this.setToken(null)
      return false
    }
  }

  async updateProfile(updates: Partial<UserProfile>): Promise<UserProfile | null> {
    try {
      const response = await this.request<{ user: UserProfile }>('/auth/profile', {
        method: 'PATCH',
        body: JSON.stringify(updates),
      })

      return response.user
    } catch (error) {
      console.error('Profile update failed:', error)
      throw error
    }
  }

  async changePassword(currentPassword: string, newPassword: string): Promise<boolean> {
    try {
      await this.request('/auth/change-password', {
        method: 'POST',
        body: JSON.stringify({
          current_password: currentPassword,
          new_password: newPassword,
        }),
      })

      return true
    } catch (error) {
      console.error('Password change failed:', error)
      throw error
    }
  }

  async requestPasswordReset(email: string): Promise<boolean> {
    try {
      await this.request('/auth/forgot-password', {
        method: 'POST',
        body: JSON.stringify({ email }),
      })

      return true
    } catch (error) {
      console.error('Password reset request failed:', error)
      throw error
    }
  }

  async verifyEmail(token: string): Promise<boolean> {
    try {
      await this.request('/auth/verify-email', {
        method: 'POST',
        body: JSON.stringify({ token }),
      })

      return true
    } catch (error) {
      console.error('Email verification failed:', error)
      throw error
    }
  }

  isAuthenticated(): boolean {
    return !!this.getToken()
  }
}

export const authApi = new AuthApiClient()
export default authApi