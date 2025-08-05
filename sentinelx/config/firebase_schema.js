// SentinelX Firebase/Firestore Schema
// Real-time authentication and synchronization

// Users collection schema
const userSchema = {
  uid: "string", // Firebase Auth UID
  email: "string",
  phone: "string",
  profile: {
    firstName: "string",
    lastName: "string",
    avatar: "string",
    location: {
      lat: "number",
      lng: "number",
      address: "string"
    }
  },
  preferences: {
    regions: ["string"], // Array of region names
    alertTypes: ["string"], // ['flood', 'heatwave', 'earthquake', etc.]
    frequency: "string", // 'instant' | 'hourly' | 'daily'
    language: "string", // 'en', 'hi', 'es', etc.
    notificationChannels: {
      email: "boolean",
      sms: "boolean",
      push: "boolean",
      telegram: "boolean"
    },
    gpsEnabled: "boolean",
    emergencyContacts: [{
      name: "string",
      phone: "string",
      relationship: "string"
    }]
  },
  stats: {
    reportsSubmitted: "number",
    alertsReceived: "number",
    accuracyScore: "number",
    reputationScore: "number"
  },
  createdAt: "timestamp",
  lastSeen: "timestamp",
  isOnline: "boolean"
};

// Alerts collection schema
const alertSchema = {
  id: "string",
  type: "string", // 'flood', 'heatwave', 'misinformation', etc.
  region: {
    name: "string",
    bounds: {
      northeast: { lat: "number", lng: "number" },
      southwest: { lat: "number", lng: "number" }
    },
    center: { lat: "number", lng: "number" },
    radius: "number" // meters
  },
  severity: "string", // 'low', 'medium', 'high', 'critical'
  message: {
    en: "string",
    hi: "string",
    es: "string",
    // other languages
  },
  confidence: "number", // 0.0 to 1.0
  source: "string", // 'weather_api', 'ml_model', 'community', 'official'
  metadata: {
    temperature: "number",
    humidity: "number",
    windSpeed: "number",
    images: ["string"], // URLs
    officialSources: ["string"],
    relatedNews: ["string"]
  },
  affectedAreas: [{
    name: "string",
    polygon: [{ lat: "number", lng: "number" }],
    estimatedPopulation: "number",
    riskLevel: "string"
  }],
  timestamp: "timestamp",
  expiresAt: "timestamp",
  isActive: "boolean",
  acknowledgedBy: ["string"], // User UIDs who acknowledged
  createdBy: "string", // UID of creator (system or admin)
  priority: "number" // 1-5, 5 being highest
};

// Community Reports collection schema
const reportSchema = {
  id: "string",
  userId: "string", // Firebase Auth UID
  userInfo: {
    name: "string",
    avatar: "string",
    reputationScore: "number"
  },
  type: "string", // 'flood', 'heatwave', 'earthquake', etc.
  location: {
    lat: "number",
    lng: "number",
    address: "string",
    accuracy: "number" // GPS accuracy in meters
  },
  description: "string",
  media: {
    images: [{
      url: "string",
      caption: "string",
      metadata: {
        timestamp: "timestamp",
        location: { lat: "number", lng: "number" },
        deviceInfo: "string"
      }
    }],
    videos: [{
      url: "string",
      duration: "number",
      thumbnail: "string"
    }],
    audioRecording: {
      url: "string",
      duration: "number",
      transcription: "string",
      language: "string"
    }
  },
  severity: "string", // User's assessment
  emergencyFlag: "boolean",
  affectedRadius: "number", // meters
  verification: {
    status: "string", // 'pending', 'verified', 'disputed', 'fake'
    confidence: "number",
    verifiedBy: "string", // Admin UID
    verifiedAt: "timestamp",
    mlScore: "number", // ML verification score
    communityVotes: {
      upvotes: "number",
      downvotes: "number",
      voters: ["string"] // User UIDs
    }
  },
  responses: [{
    userId: "string",
    message: "string",
    timestamp: "timestamp",
    isOfficial: "boolean"
  }],
  tags: ["string"], // Generated tags for searchability
  timestamp: "timestamp",
  lastUpdated: "timestamp"
};

// Misinformation Detection collection schema
const misinformationSchema = {
  id: "string",
  content: "string", // Original content
  source: {
    platform: "string", // 'twitter', 'facebook', 'whatsapp', etc.
    url: "string",
    author: "string",
    verified: "boolean"
  },
  classification: {
    category: "string", // 'fake', 'misleading', 'verified', 'opinion'
    confidence: "number",
    mlModel: "string",
    factCheckSources: ["string"]
  },
  analysis: {
    sentiment: "number", // -1 to 1
    emotionalContent: ["string"], // ['fear', 'panic', 'anger']
    linguisticMarkers: ["string"],
    imageAnalysis: {
      isAuthentic: "boolean",
      reverseImageResults: ["string"],
      manipulationDetected: "boolean"
    }
  },
  propagation: {
    shares: "number",
    reach: "number",
    velocity: "number", // viral coefficient
    geographicSpread: [{
      region: "string",
      count: "number"
    }]
  },
  relatedReports: ["string"], // Related community report IDs
  corrections: [{
    message: "string",
    evidence: ["string"],
    source: "string",
    timestamp: "timestamp"
  }],
  timestamp: "timestamp",
  lastAnalyzed: "timestamp"
};

// Real-time chat/emergency communication
const emergencyChatSchema = {
  id: "string",
  participants: ["string"], // User UIDs
  type: "string", // 'emergency', 'coordination', 'family'
  location: { lat: "number", lng: "number" },
  radius: "number", // for location-based chats
  messages: [{
    id: "string",
    senderId: "string",
    senderName: "string",
    content: "string",
    type: "string", // 'text', 'image', 'location', 'voice', 'alert'
    timestamp: "timestamp",
    readBy: [{ userId: "string", readAt: "timestamp" }],
    priority: "string" // 'normal', 'urgent', 'critical'
  }],
  metadata: {
    createdBy: "string",
    createdAt: "timestamp",
    isActive: "boolean",
    emergencyLevel: "string",
    relatedAlert: "string" // Alert ID
  }
};

// Weather data (cached for offline)
const weatherCacheSchema = {
  location: { lat: "number", lng: "number" },
  current: {
    temperature: "number",
    humidity: "number",
    windSpeed: "number",
    pressure: "number",
    visibility: "number",
    uvIndex: "number",
    condition: "string",
    icon: "string"
  },
  forecast: [{
    date: "string",
    high: "number",
    low: "number",
    condition: "string",
    precipitationChance: "number",
    windSpeed: "number"
  }],
  alerts: [{
    type: "string",
    severity: "string",
    description: "string",
    startTime: "timestamp",
    endTime: "timestamp"
  }],
  lastUpdated: "timestamp",
  source: "string"
};

// Firebase Security Rules Template
const securityRules = `
rules_version = '2';
service cloud.firestore {
  match /databases/{database}/documents {
    
    // Users can read/write their own data
    match /users/{userId} {
      allow read, write: if request.auth != null && request.auth.uid == userId;
    }
    
    // Anyone can read active alerts
    match /alerts/{alertId} {
      allow read: if resource.data.isActive == true;
      allow write: if request.auth != null && 
                      (request.auth.token.admin == true || 
                       request.auth.token.moderator == true);
    }
    
    // Users can create reports, read verified reports
    match /reports/{reportId} {
      allow read: if resource.data.verification.status == 'verified';
      allow create: if request.auth != null && 
                       request.auth.uid == request.resource.data.userId;
      allow update: if request.auth != null && 
                       (request.auth.uid == resource.data.userId ||
                        request.auth.token.admin == true);
    }
    
    // Emergency communications
    match /emergencyChats/{chatId} {
      allow read, write: if request.auth != null && 
                            request.auth.uid in resource.data.participants;
    }
    
    // Weather cache - read only for authenticated users
    match /weatherCache/{locationId} {
      allow read: if request.auth != null;
      allow write: if request.auth.token.service == true;
    }
  }
}
`;

// Cloud Functions triggers (JavaScript/Node.js)
const cloudFunctions = `
// Auto-generate alert notifications
exports.sendAlertNotifications = functions.firestore
  .document('alerts/{alertId}')
  .onCreate(async (snap, context) => {
    const alert = snap.data();
    // Find users in affected area
    // Send notifications via FCM, SMS, email
  });

// Process new community reports
exports.processNewReport = functions.firestore
  .document('reports/{reportId}')
  .onCreate(async (snap, context) => {
    const report = snap.data();
    // Run ML verification
    // Check for similar reports
    // Auto-verify if high confidence
  });

// Misinformation detection pipeline
exports.detectMisinformation = functions.firestore
  .document('misinformation/{postId}')
  .onCreate(async (snap, context) => {
    const post = snap.data();
    // Run BERT classification
    // Check against fact-check databases
    // Update classification
  });

// Real-time location updates
exports.updateUserLocation = functions.https.onCall(async (data, context) => {
  // Update user location
  // Check for nearby disasters
  // Send proximity alerts
});
`;

module.exports = {
  userSchema,
  alertSchema,
  reportSchema,
  misinformationSchema,
  emergencyChatSchema,
  weatherCacheSchema,
  securityRules,
  cloudFunctions
};