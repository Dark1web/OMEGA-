/**
 * Alert Service - Handles disaster alerts, GPS location, and news integration
 */

export interface DisasterAlert {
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
  source: 'news' | 'social' | 'official' | 'user'
  sourceUrl?: string
  credibility: {
    score: number
    isVerified: boolean
    aiAnalysis: string
  }
  timestamp: string
  affectedRadius: number
  casualties?: number
  damage?: string
  emergencyContacts?: string[]
}

export interface NewsSource {
  id: string
  name: string
  url: string
  apiKey?: string
  credibility: number
}

export interface GPSLocation {
  lat: number
  lng: number
  accuracy?: number
  timestamp: string
}

class AlertService {
  private newsSources: NewsSource[] = [
    {
      id: 'newsapi',
      name: 'NewsAPI',
      url: 'https://newsapi.org/v2/everything',
      credibility: 0.8
    },
    {
      id: 'guardian',
      name: 'The Guardian',
      url: 'https://content.guardianapis.com/search',
      credibility: 0.9
    },
    {
      id: 'reuters',
      name: 'Reuters',
      url: 'https://api.reuters.com/v1/articles',
      credibility: 0.85
    }
  ]

  private disasterKeywords = [
    'flood', 'fire', 'earthquake', 'tsunami', 'cyclone', 'landslide',
    'disaster', 'emergency', 'evacuation', 'damage', 'casualties',
    'rescue', 'relief', 'emergency response', 'natural disaster'
  ]

  private locationKeywords = [
    'india', 'delhi', 'mumbai', 'bangalore', 'chennai', 'kolkata',
    'hyderabad', 'pune', 'ahmedabad', 'jaipur', 'lucknow', 'kanpur'
  ]

  /**
   * Get user's current GPS location
   */
  async getCurrentLocation(): Promise<GPSLocation> {
    return new Promise((resolve, reject) => {
      if (!navigator.geolocation) {
        reject(new Error('Geolocation is not supported by this browser'))
        return
      }

      navigator.geolocation.getCurrentPosition(
        (position) => {
          resolve({
            lat: position.coords.latitude,
            lng: position.coords.longitude,
            accuracy: position.coords.accuracy,
            timestamp: new Date().toISOString()
          })
        },
        (error) => {
          reject(new Error(`Geolocation error: ${error.message}`))
        },
        {
          enableHighAccuracy: true,
          timeout: 10000,
          maximumAge: 300000 // 5 minutes
        }
      )
    })
  }

  /**
   * Fetch disaster-related news from multiple sources
   */
  async fetchDisasterNews(location?: GPSLocation): Promise<any[]> {
    const newsPromises = this.newsSources.map(async (source) => {
      try {
        const query = this.buildNewsQuery(location)
        const response = await fetch(`${source.url}?${query}`)
        
        if (!response.ok) {
          throw new Error(`News API error: ${response.status}`)
        }

        const data = await response.json()
        return this.parseNewsData(data, source)
      } catch (error) {
        console.error(`Error fetching from ${source.name}:`, error)
        return []
      }
    })

    const results = await Promise.all(newsPromises)
    return results.flat()
  }

  /**
   * Build query string for news API
   */
  private buildNewsQuery(location?: GPSLocation): string {
    const params = new URLSearchParams()
    
    // Add disaster keywords
    const keywords = this.disasterKeywords.join(' OR ')
    params.append('q', keywords)
    
    // Add location if available
    if (location) {
      params.append('location', `${location.lat},${location.lng}`)
    }
    
    // Add date range (last 24 hours)
    const yesterday = new Date()
    yesterday.setDate(yesterday.getDate() - 1)
    params.append('from', yesterday.toISOString())
    
    // Add language and sort
    params.append('language', 'en')
    params.append('sortBy', 'publishedAt')
    
    return params.toString()
  }

  /**
   * Parse news data and extract disaster information
   */
  private parseNewsData(data: any, source: NewsSource): any[] {
    const articles = data.articles || data.response?.results || []
    
    return articles.map((article: any) => ({
      id: article.url || article.id,
      title: article.title,
      description: article.description || article.summary,
      url: article.url,
      publishedAt: article.publishedAt || article.webPublicationDate,
      source: source.name,
      credibility: source.credibility
    }))
  }

  /**
   * Use Gemini AI to analyze and classify news content
   */
  async analyzeWithGemini(content: string): Promise<{
    isDisaster: boolean
    type: string
    severity: string
    location: string
    summary: string
    credibility: number
  }> {
    // Mock Gemini AI analysis for demo
    // In production, this would call the actual Gemini API
    const mockAnalysis = {
      isDisaster: content.toLowerCase().includes('disaster') || 
                  content.toLowerCase().includes('flood') ||
                  content.toLowerCase().includes('fire'),
      type: this.classifyDisasterType(content),
      severity: this.assessSeverity(content),
      location: this.extractLocation(content),
      summary: content.substring(0, 200) + '...',
      credibility: Math.random() * 0.3 + 0.7 // 0.7-1.0 range
    }

    return mockAnalysis
  }

  /**
   * Classify disaster type from content
   */
  private classifyDisasterType(content: string): string {
    const lowerContent = content.toLowerCase()
    
    if (lowerContent.includes('flood')) return 'flood'
    if (lowerContent.includes('fire')) return 'fire'
    if (lowerContent.includes('earthquake')) return 'earthquake'
    if (lowerContent.includes('tsunami')) return 'tsunami'
    if (lowerContent.includes('cyclone')) return 'cyclone'
    if (lowerContent.includes('landslide')) return 'landslide'
    
    return 'other'
  }

  /**
   * Assess severity from content
   */
  private assessSeverity(content: string): string {
    const lowerContent = content.toLowerCase()
    
    if (lowerContent.includes('critical') || lowerContent.includes('casualties')) {
      return 'critical'
    }
    if (lowerContent.includes('severe') || lowerContent.includes('damage')) {
      return 'high'
    }
    if (lowerContent.includes('moderate')) {
      return 'medium'
    }
    
    return 'low'
  }

  /**
   * Extract location from content
   */
  private extractLocation(content: string): string {
    const lowerContent = content.toLowerCase()
    
    for (const location of this.locationKeywords) {
      if (lowerContent.includes(location)) {
        return location
      }
    }
    
    return 'Unknown'
  }

  /**
   * Get all disaster alerts near a location
   */
  async getNearbyAlerts(location: GPSLocation, radius: number = 50): Promise<DisasterAlert[]> {
    try {
      // Fetch news data
      const newsData = await this.fetchDisasterNews(location)
      
      // Analyze each news item with Gemini AI
      const alerts: DisasterAlert[] = []
      
      for (const news of newsData) {
        const analysis = await this.analyzeWithGemini(news.description)
        
        if (analysis.isDisaster) {
          const alert: DisasterAlert = {
            id: news.id,
            type: analysis.type as any,
            severity: analysis.severity as any,
            title: news.title,
            description: analysis.summary,
            location: {
              lat: location.lat + (Math.random() - 0.5) * 0.1, // Mock nearby location
              lng: location.lng + (Math.random() - 0.5) * 0.1,
              address: analysis.location,
              city: analysis.location,
              state: 'India'
            },
            source: 'news',
            sourceUrl: news.url,
            credibility: {
              score: analysis.credibility,
              isVerified: news.credibility > 0.8,
              aiAnalysis: `AI classified as ${analysis.type} with ${analysis.severity} severity`
            },
            timestamp: news.publishedAt,
            affectedRadius: Math.random() * 10 + 1,
            casualties: Math.floor(Math.random() * 50),
            damage: 'Infrastructure and property damage reported',
            emergencyContacts: ['112', '100', '101']
          }
          
          alerts.push(alert)
        }
      }
      
      return alerts
    } catch (error) {
      console.error('Error fetching nearby alerts:', error)
      return []
    }
  }

  /**
   * Get alerts by type for donut chart
   */
  async getAlertsByType(): Promise<Record<string, number>> {
    const mockData = {
      'flood': 15,
      'fire': 8,
      'earthquake': 3,
      'cyclone': 2,
      'landslide': 4,
      'other': 6
    }
    
    return mockData
  }

  /**
   * Subscribe to real-time alerts
   */
  subscribeToAlerts(callback: (alert: DisasterAlert) => void): () => void {
    // Mock real-time updates
    const interval = setInterval(() => {
      const mockAlert: DisasterAlert = {
        id: `alert-${Date.now()}`,
        type: 'flood',
        severity: 'medium',
        title: 'New flood alert detected',
        description: 'Heavy rainfall causing flooding in nearby areas',
        location: {
          lat: 28.6139,
          lng: 77.2090,
          address: 'New Delhi',
          city: 'New Delhi',
          state: 'Delhi'
        },
        source: 'official',
        credibility: {
          score: 0.9,
          isVerified: true,
          aiAnalysis: 'Verified official source'
        },
        timestamp: new Date().toISOString(),
        affectedRadius: 5,
        emergencyContacts: ['112', '100']
      }
      
      callback(mockAlert)
    }, 30000) // Every 30 seconds
    
    return () => clearInterval(interval)
  }
}

export const alertService = new AlertService() 