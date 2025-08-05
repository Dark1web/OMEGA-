/**
 * Report Service - Handles disaster reports, news scraping, and AI classification
 */

export interface DisasterReport {
  id: string
  type: 'flood' | 'fire' | 'earthquake' | 'tsunami' | 'cyclone' | 'landslide' | 'other'
  severity: 'low' | 'medium' | 'high' | 'critical'
  title: string
  description: string
  location: {
    lat: number
    lng: number
    address: string
    city: string
    state: string
  }
  source: 'news' | 'social' | 'user' | 'official'
  sourceUrl?: string
  media?: {
    images?: string[]
    videos?: string[]
  }
  user?: {
    id: string
    name: string
    avatar?: string
    reputation: number
  }
  aiAnalysis: {
    isReliable: boolean
    confidence: number
    summary: string
    classification: string
    keywords: string[]
  }
  timestamp: string
  verified: boolean
  verificationScore: number
  tags: string[]
  emergencyLevel: 'normal' | 'warning' | 'emergency'
}

export interface ReportFilter {
  type?: string
  severity?: string
  state?: string
  city?: string
  dateRange?: {
    start: string
    end: string
  }
  verified?: boolean
  source?: string
}

class ReportService {
  private socialMediaSources = [
    {
      id: 'twitter',
      name: 'Twitter/X',
      url: 'https://api.twitter.com/2/tweets/search/recent',
      credibility: 0.6
    },
    {
      id: 'reddit',
      name: 'Reddit',
      url: 'https://www.reddit.com/r/india/search.json',
      credibility: 0.5
    }
  ]

  /**
   * Fetch disaster reports from multiple sources
   */
  async fetchReports(filters?: ReportFilter): Promise<DisasterReport[]> {
    try {
      // Fetch from news sources
      const newsReports = await this.fetchNewsReports(filters)
      
      // Fetch from social media
      const socialReports = await this.fetchSocialReports(filters)
      
      // Fetch user-submitted reports
      const userReports = await this.fetchUserReports(filters)
      
      // Combine and analyze all reports
      const allReports = [...newsReports, ...socialReports, ...userReports]
      
      // Analyze each report with Gemini AI
      const analyzedReports = await Promise.all(
        allReports.map(report => this.analyzeReportWithAI(report))
      )
      
      return analyzedReports.filter(report => report.aiAnalysis.isReliable)
    } catch (error) {
      console.error('Error fetching reports:', error)
      return []
    }
  }

  /**
   * Fetch reports from news sources
   */
  private async fetchNewsReports(filters?: ReportFilter): Promise<Partial<DisasterReport>[]> {
    // Mock news reports
    const mockNewsReports: Partial<DisasterReport>[] = [
      {
        id: 'news-1',
        type: 'flood',
        severity: 'high',
        title: 'Heavy rainfall causes flooding in Mumbai',
        description: 'Mumbai experiences heavy rainfall leading to severe flooding in several areas. Traffic disrupted and schools closed.',
        location: {
          lat: 19.0760,
          lng: 72.8777,
          address: 'Mumbai, Maharashtra',
          city: 'Mumbai',
          state: 'Maharashtra'
        },
        source: 'news',
        sourceUrl: 'https://example.com/news/flood-mumbai',
        timestamp: new Date().toISOString(),
        tags: ['flood', 'rainfall', 'mumbai', 'traffic']
      },
      {
        id: 'news-2',
        type: 'fire',
        severity: 'medium',
        title: 'Factory fire in Delhi industrial area',
        description: 'Fire breaks out in a factory in Delhi industrial area. Firefighters working to control the blaze.',
        location: {
          lat: 28.6139,
          lng: 77.2090,
          address: 'Delhi Industrial Area',
          city: 'Delhi',
          state: 'Delhi'
        },
        source: 'news',
        sourceUrl: 'https://example.com/news/fire-delhi',
        timestamp: new Date(Date.now() - 3600000).toISOString(), // 1 hour ago
        tags: ['fire', 'factory', 'delhi', 'industrial']
      }
    ]
    
    return mockNewsReports
  }

  /**
   * Fetch reports from social media
   */
  private async fetchSocialReports(filters?: ReportFilter): Promise<Partial<DisasterReport>[]> {
    // Mock social media reports
    const mockSocialReports: Partial<DisasterReport>[] = [
      {
        id: 'social-1',
        type: 'earthquake',
        severity: 'low',
        title: 'Minor earthquake felt in Bangalore',
        description: 'Residents in Bangalore report feeling a minor earthquake. No damage reported.',
        location: {
          lat: 12.9716,
          lng: 77.5946,
          address: 'Bangalore, Karnataka',
          city: 'Bangalore',
          state: 'Karnataka'
        },
        source: 'social',
        sourceUrl: 'https://twitter.com/user/status/123',
        timestamp: new Date(Date.now() - 1800000).toISOString(), // 30 minutes ago
        tags: ['earthquake', 'bangalore', 'minor']
      }
    ]
    
    return mockSocialReports
  }

  /**
   * Fetch user-submitted reports
   */
  private async fetchUserReports(filters?: ReportFilter): Promise<Partial<DisasterReport>[]> {
    // Mock user reports
    const mockUserReports: Partial<DisasterReport>[] = [
      {
        id: 'user-1',
        type: 'landslide',
        severity: 'high',
        title: 'Landslide blocks highway in Himachal Pradesh',
        description: 'Major landslide reported on NH-5 in Himachal Pradesh. Road completely blocked.',
        location: {
          lat: 31.1048,
          lng: 77.1734,
          address: 'Shimla, Himachal Pradesh',
          city: 'Shimla',
          state: 'Himachal Pradesh'
        },
        source: 'user',
        media: {
          images: ['https://example.com/landslide-image.jpg']
        },
        user: {
          id: 'user-123',
          name: 'Local Resident',
          reputation: 0.8
        },
        timestamp: new Date(Date.now() - 900000).toISOString(), // 15 minutes ago
        tags: ['landslide', 'highway', 'himachal', 'road-block']
      }
    ]
    
    return mockUserReports
  }

  /**
   * Analyze report with Gemini AI
   */
  private async analyzeReportWithAI(report: Partial<DisasterReport>): Promise<DisasterReport> {
    // Mock AI analysis
    const aiAnalysis = {
      isReliable: Math.random() > 0.3, // 70% reliable
      confidence: Math.random() * 0.4 + 0.6, // 0.6-1.0
      summary: `AI analysis: ${report.type} event with ${report.severity} severity in ${report.location?.city}`,
      classification: report.type || 'other',
      keywords: report.tags || []
    }

    return {
      ...report,
      aiAnalysis,
      verified: aiAnalysis.isReliable && aiAnalysis.confidence > 0.8,
      verificationScore: aiAnalysis.confidence,
      emergencyLevel: this.calculateEmergencyLevel(report.severity || 'low', aiAnalysis.confidence)
    } as DisasterReport
  }

  /**
   * Calculate emergency level based on severity and AI confidence
   */
  private calculateEmergencyLevel(severity: string, confidence: number): 'normal' | 'warning' | 'emergency' {
    if (severity === 'critical' && confidence > 0.8) return 'emergency'
    if (severity === 'high' || (severity === 'medium' && confidence > 0.7)) return 'warning'
    return 'normal'
  }

  /**
   * Submit a new user report
   */
  async submitReport(reportData: {
    type: string
    severity: string
    title: string
    description: string
    location: {
      lat: number
      lng: number
      address: string
    }
    media?: {
      images?: File[]
      videos?: File[]
    }
  }): Promise<{ success: boolean; reportId?: string; error?: string }> {
    try {
      // Mock report submission
      const reportId = `user-report-${Date.now()}`
      
      // In production, this would upload to backend
      console.log('Submitting report:', reportData)
      
      return {
        success: true,
        reportId
      }
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Failed to submit report'
      }
    }
  }

  /**
   * Get reports by state/city
   */
  async getReportsByLocation(state?: string, city?: string): Promise<DisasterReport[]> {
    const filters: ReportFilter = {}
    if (state) filters.state = state
    if (city) filters.city = city
    
    return this.fetchReports(filters)
  }

  /**
   * Get reports by type
   */
  async getReportsByType(type: string): Promise<DisasterReport[]> {
    return this.fetchReports({ type })
  }

  /**
   * Get verified reports only
   */
  async getVerifiedReports(): Promise<DisasterReport[]> {
    return this.fetchReports({ verified: true })
  }

  /**
   * Get reports statistics
   */
  async getReportStats(): Promise<{
    total: number
    byType: Record<string, number>
    byState: Record<string, number>
    verified: number
    unverified: number
  }> {
    const reports = await this.fetchReports()
    
    const byType: Record<string, number> = {}
    const byState: Record<string, number> = {}
    let verified = 0
    let unverified = 0
    
    reports.forEach(report => {
      // Count by type
      byType[report.type] = (byType[report.type] || 0) + 1
      
      // Count by state
      byState[report.location.state] = (byState[report.location.state] || 0) + 1
      
      // Count verified/unverified
      if (report.verified) {
        verified++
      } else {
        unverified++
      }
    })
    
    return {
      total: reports.length,
      byType,
      byState,
      verified,
      unverified
    }
  }

  /**
   * Subscribe to real-time reports
   */
  subscribeToReports(callback: (report: DisasterReport) => void): () => void {
    // Mock real-time updates
    const interval = setInterval(() => {
      const mockReport: DisasterReport = {
        id: `report-${Date.now()}`,
        type: 'flood',
        severity: 'medium',
        title: 'New flood report from user',
        description: 'User reports flooding in local area',
        location: {
          lat: 28.6139,
          lng: 77.2090,
          address: 'New Delhi',
          city: 'New Delhi',
          state: 'Delhi'
        },
        source: 'user',
        user: {
          id: 'user-456',
          name: 'Local User',
          reputation: 0.7
        },
        aiAnalysis: {
          isReliable: true,
          confidence: 0.8,
          summary: 'AI verified user report',
          classification: 'flood',
          keywords: ['flood', 'user-report']
        },
        timestamp: new Date().toISOString(),
        verified: true,
        verificationScore: 0.8,
        tags: ['flood', 'user-report'],
        emergencyLevel: 'warning'
      }
      
      callback(mockReport)
    }, 45000) // Every 45 seconds
    
    return () => clearInterval(interval)
  }
}

export const reportService = new ReportService() 