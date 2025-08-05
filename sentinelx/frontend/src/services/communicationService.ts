/**
 * Communication Service - Handles chat, emergency contacts, and government helplines
 */

export interface ChatMessage {
  id: string
  userId: string
  userName: string
  userAvatar?: string
  message: string
  timestamp: string
  location: {
    lat: number
    lng: number
    city: string
    state: string
  }
  isEmergency: boolean
  messageType: 'text' | 'location' | 'emergency' | 'system'
}

export interface ChatRoom {
  id: string
  name: string
  location: {
    city: string
    state: string
    bounds: {
      north: number
      south: number
      east: number
      west: number
    }
  }
  participants: number
  lastMessage?: ChatMessage
  isActive: boolean
}

export interface EmergencyContact {
  id: string
  name: string
  phone: string
  type: 'police' | 'fire' | 'ambulance' | 'rescue' | 'government'
  state: string
  city?: string
  description: string
  isVerified: boolean
}

export interface GovernmentHelpline {
  id: string
  name: string
  phone: string
  website?: string
  state: string
  services: string[]
  description: string
  isActive: boolean
}

export interface SOSAlert {
  id: string
  userId: string
  userName: string
  location: {
    lat: number
    lng: number
    address: string
  }
  message: string
  timestamp: string
  status: 'active' | 'responded' | 'resolved'
  responders: string[]
  emergencyType: 'medical' | 'fire' | 'police' | 'rescue' | 'other'
}

class CommunicationService {
  private emergencyContacts: EmergencyContact[] = [
    {
      id: 'police-100',
      name: 'Police Emergency',
      phone: '100',
      type: 'police',
      state: 'All India',
      description: 'Emergency police helpline',
      isVerified: true
    },
    {
      id: 'fire-101',
      name: 'Fire Emergency',
      phone: '101',
      type: 'fire',
      state: 'All India',
      description: 'Emergency fire services',
      isVerified: true
    },
    {
      id: 'ambulance-102',
      name: 'Ambulance Emergency',
      phone: '102',
      type: 'ambulance',
      state: 'All India',
      description: 'Emergency ambulance services',
      isVerified: true
    },
    {
      id: 'disaster-108',
      name: 'Disaster Management',
      phone: '108',
      type: 'rescue',
      state: 'All India',
      description: 'National disaster management helpline',
      isVerified: true
    }
  ]

  private governmentHelplines: GovernmentHelpline[] = [
    {
      id: 'ndma',
      name: 'National Disaster Management Authority',
      phone: '011-26701728',
      website: 'https://ndma.gov.in',
      state: 'Delhi',
      services: ['disaster-response', 'coordination', 'relief'],
      description: 'Central authority for disaster management',
      isActive: true
    },
    {
      id: 'ndrf',
      name: 'National Disaster Response Force',
      phone: '011-23438000',
      website: 'https://ndrf.gov.in',
      state: 'Delhi',
      services: ['rescue', 'relief', 'evacuation'],
      description: 'Specialized force for disaster response',
      isActive: true
    },
    {
      id: 'mumbai-disaster',
      name: 'Mumbai Disaster Management',
      phone: '022-22621855',
      state: 'Maharashtra',
      services: ['local-response', 'coordination'],
      description: 'Mumbai city disaster management',
      isActive: true
    }
  ]

  /**
   * Get emergency contacts by state
   */
  async getEmergencyContacts(state?: string): Promise<EmergencyContact[]> {
    if (state) {
      return this.emergencyContacts.filter(contact => 
        contact.state === 'All India' || contact.state === state
      )
    }
    return this.emergencyContacts
  }

  /**
   * Get government helplines by state
   */
  async getGovernmentHelplines(state?: string): Promise<GovernmentHelpline[]> {
    if (state) {
      return this.governmentHelplines.filter(helpline => 
        helpline.state === state
      )
    }
    return this.governmentHelplines
  }

  /**
   * Get chat rooms by location
   */
  async getChatRooms(location: { lat: number; lng: number }): Promise<ChatRoom[]> {
    // Mock chat rooms based on location
    const mockRooms: ChatRoom[] = [
      {
        id: 'delhi-chat',
        name: 'Delhi Emergency Chat',
        location: {
          city: 'Delhi',
          state: 'Delhi',
          bounds: {
            north: 28.9,
            south: 28.4,
            east: 77.3,
            west: 77.0
          }
        },
        participants: 45,
        isActive: true
      },
      {
        id: 'mumbai-chat',
        name: 'Mumbai Emergency Chat',
        location: {
          city: 'Mumbai',
          state: 'Maharashtra',
          bounds: {
            north: 19.3,
            south: 18.9,
            east: 73.0,
            west: 72.7
          }
        },
        participants: 32,
        isActive: true
      }
    ]

    // Filter rooms based on user location
    return mockRooms.filter(room => {
      const { bounds } = room.location
      return location.lat >= bounds.south && 
             location.lat <= bounds.north && 
             location.lng >= bounds.west && 
             location.lng <= bounds.east
    })
  }

  /**
   * Get chat messages for a room
   */
  async getChatMessages(roomId: string): Promise<ChatMessage[]> {
    // Mock chat messages
    const mockMessages: ChatMessage[] = [
      {
        id: 'msg-1',
        userId: 'user-123',
        userName: 'Local Resident',
        message: 'Heavy rainfall in my area. Roads are flooded.',
        timestamp: new Date(Date.now() - 300000).toISOString(), // 5 minutes ago
        location: {
          lat: 28.6139,
          lng: 77.2090,
          city: 'Delhi',
          state: 'Delhi'
        },
        isEmergency: false,
        messageType: 'text'
      },
      {
        id: 'msg-2',
        userId: 'user-456',
        userName: 'Emergency Responder',
        message: 'Rescue team dispatched to affected areas.',
        timestamp: new Date(Date.now() - 180000).toISOString(), // 3 minutes ago
        location: {
          lat: 28.6139,
          lng: 77.2090,
          city: 'Delhi',
          state: 'Delhi'
        },
        isEmergency: true,
        messageType: 'text'
      }
    ]

    return mockMessages
  }

  /**
   * Send a chat message
   */
  async sendMessage(roomId: string, message: {
    userId: string
    userName: string
    message: string
    location: { lat: number; lng: number; city: string; state: string }
    isEmergency?: boolean
  }): Promise<{ success: boolean; messageId?: string; error?: string }> {
    try {
      const messageId = `msg-${Date.now()}`
      
      // In production, this would send to backend
      console.log('Sending message:', { roomId, ...message })
      
      return {
        success: true,
        messageId
      }
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Failed to send message'
      }
    }
  }

  /**
   * Send SOS alert
   */
  async sendSOSAlert(alertData: {
    userId: string
    userName: string
    location: { lat: number; lng: number; address: string }
    message: string
    emergencyType: string
  }): Promise<{ success: boolean; alertId?: string; error?: string }> {
    try {
      const alertId = `sos-${Date.now()}`
      
      // In production, this would send to emergency services
      console.log('Sending SOS alert:', alertData)
      
      return {
        success: true,
        alertId
      }
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Failed to send SOS alert'
      }
    }
  }

  /**
   * Get active SOS alerts
   */
  async getActiveSOSAlerts(): Promise<SOSAlert[]> {
    // Mock active SOS alerts
    const mockAlerts: SOSAlert[] = [
      {
        id: 'sos-1',
        userId: 'user-789',
        userName: 'Emergency User',
        location: {
          lat: 28.6139,
          lng: 77.2090,
          address: 'New Delhi, Delhi'
        },
        message: 'Need immediate medical assistance',
        timestamp: new Date(Date.now() - 600000).toISOString(), // 10 minutes ago
        status: 'active',
        responders: ['emergency-team-1'],
        emergencyType: 'medical'
      }
    ]

    return mockAlerts.filter(alert => alert.status === 'active')
  }

  /**
   * Subscribe to chat messages
   */
  subscribeToChat(roomId: string, callback: (message: ChatMessage) => void): () => void {
    // Mock real-time chat updates
    const interval = setInterval(() => {
      const mockMessage: ChatMessage = {
        id: `msg-${Date.now()}`,
        userId: 'system',
        userName: 'System',
        message: 'New emergency alert in your area',
        timestamp: new Date().toISOString(),
        location: {
          lat: 28.6139,
          lng: 77.2090,
          city: 'Delhi',
          state: 'Delhi'
        },
        isEmergency: true,
        messageType: 'system'
      }
      
      callback(mockMessage)
    }, 60000) // Every minute
    
    return () => clearInterval(interval)
  }

  /**
   * Subscribe to SOS alerts
   */
  subscribeToSOSAlerts(callback: (alert: SOSAlert) => void): () => void {
    // Mock real-time SOS updates
    const interval = setInterval(() => {
      const mockAlert: SOSAlert = {
        id: `sos-${Date.now()}`,
        userId: 'user-emergency',
        userName: 'Emergency User',
        location: {
          lat: 28.6139,
          lng: 77.2090,
          address: 'New Delhi, Delhi'
        },
        message: 'Emergency situation requiring immediate assistance',
        timestamp: new Date().toISOString(),
        status: 'active',
        responders: [],
        emergencyType: 'rescue'
      }
      
      callback(mockAlert)
    }, 120000) // Every 2 minutes
    
    return () => clearInterval(interval)
  }

  /**
   * Get emergency statistics
   */
  async getEmergencyStats(): Promise<{
    activeAlerts: number
    activeSOS: number
    responders: number
    resolvedToday: number
  }> {
    return {
      activeAlerts: 5,
      activeSOS: 2,
      responders: 12,
      resolvedToday: 8
    }
  }
}

export const communicationService = new CommunicationService() 