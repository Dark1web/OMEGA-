/**
 * Backend Connection Test Utility
 * Tests connectivity with the FastAPI backend
 */

import { apiClient } from '@/services/api'

export interface BackendTestResult {
  success: boolean
  message: string
  details?: any
  timestamp: string
}

export async function testBackendConnection(): Promise<BackendTestResult> {
  const timestamp = new Date().toISOString()
  
  try {
    // Test basic health endpoint
    const response = await fetch('http://localhost:8000/health')
    
    if (!response.ok) {
      return {
        success: false,
        message: `Backend health check failed: ${response.status} ${response.statusText}`,
        timestamp
      }
    }
    
    const healthData = await response.json()
    
    return {
      success: true,
      message: 'Backend connection successful',
      details: healthData,
      timestamp
    }
  } catch (error) {
    return {
      success: false,
      message: `Backend connection failed: ${error instanceof Error ? error.message : 'Unknown error'}`,
      timestamp
    }
  }
}

export async function testDashboardAPI(): Promise<BackendTestResult> {
  const timestamp = new Date().toISOString()
  
  try {
    const response = await apiClient.getDashboardMetrics()
    
    if (response.error) {
      return {
        success: false,
        message: `Dashboard API failed: ${response.error}`,
        timestamp
      }
    }
    
    return {
      success: true,
      message: 'Dashboard API working correctly',
      details: response.data,
      timestamp
    }
  } catch (error) {
    return {
      success: false,
      message: `Dashboard API test failed: ${error instanceof Error ? error.message : 'Unknown error'}`,
      timestamp
    }
  }
}

export async function runAllTests(): Promise<BackendTestResult[]> {
  console.log('🧪 Running backend connectivity tests...')
  
  const results = await Promise.all([
    testBackendConnection(),
    testDashboardAPI()
  ])
  
  const successCount = results.filter(r => r.success).length
  console.log(`✅ ${successCount}/${results.length} tests passed`)
  
  return results
}