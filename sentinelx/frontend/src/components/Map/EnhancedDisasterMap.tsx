import React, { useEffect, useRef, useState } from 'react'
import { MapContainer, TileLayer, Marker, Popup, Circle, useMap, useMapEvents } from 'react-leaflet'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import { alertService, DisasterAlert, GPSLocation } from '@/services/alertService'
import { reportService, DisasterReport } from '@/services/reportService'
import { communicationService, SOSAlert } from '@/services/communicationService'

// Fix for default markers
delete (L.Icon.Default.prototype as any)._getIconUrl
L.Icon.Default.mergeOptions({
  iconRetinaUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-icon-2x.png',
  iconUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-icon.png',
  shadowUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-shadow.png',
})

interface MapLayers {
  alerts: boolean
  reports: boolean
  users: boolean
  weather: boolean
  sos: boolean
}

interface MapSettings {
  mapType: 'default' | 'satellite' | 'terrain'
  darkMode: boolean
  showHeatmap: boolean
}

const DisasterMapComponent: React.FC = () => {
  const [userLocation, setUserLocation] = useState<GPSLocation | null>(null)
  const [alerts, setAlerts] = useState<DisasterAlert[]>([])
  const [reports, setReports] = useState<DisasterReport[]>([])
  const [sosAlerts, setSosAlerts] = useState<SOSAlert[]>([])
  const [searchQuery, setSearchQuery] = useState('')
  const [searchResults, setSearchResults] = useState<any[]>([])
  const [layers, setLayers] = useState<MapLayers>({
    alerts: true,
    reports: true,
    users: true,
    weather: false,
    sos: true
  })
  const [settings, setSettings] = useState<MapSettings>({
    mapType: 'default',
    darkMode: false,
    showHeatmap: false
  })
  const [loading, setLoading] = useState(true)
  const mapRef = useRef<L.Map | null>(null)

  // Get user location on component mount
  useEffect(() => {
    const getUserLocation = async () => {
      try {
        const location = await alertService.getCurrentLocation()
        setUserLocation(location)
        setLoading(false)
      } catch (error) {
        console.error('Error getting user location:', error)
        // Fallback to Delhi coordinates
        setUserLocation({
          lat: 28.6139,
          lng: 77.2090,
          timestamp: new Date().toISOString()
        })
        setLoading(false)
      }
    }

    getUserLocation()
  }, [])

  // Load alerts and reports when user location changes
  useEffect(() => {
    if (!userLocation) return

    const loadMapData = async () => {
      try {
        const [alertsData, reportsData, sosData] = await Promise.all([
          alertService.getNearbyAlerts(userLocation),
          reportService.fetchReports(),
          communicationService.getActiveSOSAlerts()
        ])

        setAlerts(alertsData)
        setReports(reportsData)
        setSosAlerts(sosData)
      } catch (error) {
        console.error('Error loading map data:', error)
      }
    }

    loadMapData()
  }, [userLocation])

  // Subscribe to real-time updates
  useEffect(() => {
    if (!userLocation) return

    const unsubscribeAlerts = alertService.subscribeToAlerts((alert) => {
      setAlerts(prev => [...prev, alert])
    })

    const unsubscribeReports = reportService.subscribeToReports((report) => {
      setReports(prev => [...prev, report])
    })

    const unsubscribeSOS = communicationService.subscribeToSOSAlerts((alert) => {
      setSosAlerts(prev => [...prev, alert])
    })

    return () => {
      unsubscribeAlerts()
      unsubscribeReports()
      unsubscribeSOS()
    }
  }, [userLocation])

  // Search functionality
  const handleSearch = async (query: string) => {
    if (!query.trim()) {
      setSearchResults([])
      return
    }

    // Mock search results
    const mockResults = [
      {
        name: 'New Delhi',
        lat: 28.6139,
        lng: 77.2090,
        type: 'city'
      },
      {
        name: 'Mumbai',
        lat: 19.0760,
        lng: 72.8777,
        type: 'city'
      },
      {
        name: 'Bangalore',
        lat: 12.9716,
        lng: 77.5946,
        type: 'city'
      }
    ].filter(result => 
      result.name.toLowerCase().includes(query.toLowerCase())
    )

    setSearchResults(mockResults)
  }

  const handleSearchSelect = (result: any) => {
    if (mapRef.current) {
      mapRef.current.setView([result.lat, result.lng], 12)
    }
    setSearchQuery('')
    setSearchResults([])
  }

  // Custom markers
  const createCustomIcon = (type: string, severity: string) => {
    const colors: Record<string, string> = {
      flood: '#0066cc',
      fire: '#ff6600',
      earthquake: '#cc3300',
      tsunami: '#0066cc',
      cyclone: '#9933cc',
      landslide: '#996633',
      other: '#666666'
    }

    const sizes: Record<string, number> = {
      low: 20,
      medium: 25,
      high: 30,
      critical: 35
    }

    return L.divIcon({
      className: 'custom-marker',
      html: `
        <div style="
          width: ${sizes[severity]}px;
          height: ${sizes[severity]}px;
          background-color: ${colors[type]};
          border: 2px solid white;
          border-radius: 50%;
          display: flex;
          align-items: center;
          justify-content: center;
          color: white;
          font-weight: bold;
          font-size: 12px;
          box-shadow: 0 2px 4px rgba(0,0,0,0.3);
        ">
          ${type.charAt(0).toUpperCase()}
        </div>
      `,
      iconSize: [sizes[severity], sizes[severity]],
      iconAnchor: [sizes[severity] / 2, sizes[severity] / 2]
    })
  }

  const createSOSIcon = () => {
    return L.divIcon({
      className: 'sos-marker',
      html: `
        <div style="
          width: 40px;
          height: 40px;
          background-color: #ff0000;
          border: 3px solid white;
          border-radius: 50%;
          display: flex;
          align-items: center;
          justify-content: center;
          color: white;
          font-weight: bold;
          font-size: 16px;
          box-shadow: 0 4px 8px rgba(255,0,0,0.5);
          animation: pulse 1s infinite;
        ">
          SOS
        </div>
        <style>
          @keyframes pulse {
            0% { transform: scale(1); }
            50% { transform: scale(1.1); }
            100% { transform: scale(1); }
          }
        </style>
      `,
      iconSize: [40, 40],
      iconAnchor: [20, 20]
    })
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center h-96">
        <div className="text-lg">Loading map...</div>
      </div>
    )
  }

  const defaultCenter = userLocation || { lat: 28.6139, lng: 77.2090 }

  return (
    <div className="relative h-full">
      {/* Search Bar */}
      <div className="absolute top-4 left-4 z-[1000] w-80">
        <div className="relative">
          <input
            type="text"
            placeholder="Search location..."
            value={searchQuery}
            onChange={(e) => {
              setSearchQuery(e.target.value)
              handleSearch(e.target.value)
            }}
            className="w-full px-4 py-2 border border-gray-300 rounded-lg shadow-lg bg-white"
          />
          {searchResults.length > 0 && (
            <div className="absolute top-full left-0 right-0 bg-white border border-gray-300 rounded-lg shadow-lg mt-1 max-h-60 overflow-y-auto">
              {searchResults.map((result, index) => (
                <div
                  key={index}
                  onClick={() => handleSearchSelect(result)}
                  className="px-4 py-2 hover:bg-gray-100 cursor-pointer"
                >
                  {result.name}
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Layer Controls */}
      <div className="absolute top-4 right-4 z-[1000] bg-white rounded-lg shadow-lg p-4">
        <h3 className="font-semibold mb-2">Layers</h3>
        {Object.entries(layers).map(([key, value]) => (
          <label key={key} className="flex items-center space-x-2 mb-2">
            <input
              type="checkbox"
              checked={value}
              onChange={(e) => setLayers(prev => ({ ...prev, [key]: e.target.checked }))}
              className="rounded"
            />
            <span className="capitalize">{key}</span>
          </label>
        ))}
      </div>

      {/* Map Container */}
      <MapContainer
        center={[defaultCenter.lat, defaultCenter.lng]}
        zoom={10}
        className="h-full w-full"
        ref={mapRef}
      >
        <TileLayer
          url={
            settings.mapType === 'satellite'
              ? 'https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}'
              : settings.mapType === 'terrain'
              ? 'https://{s}.tile.opentopomap.org/{z}/{x}/{y}.png'
              : 'https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png'
          }
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
        />

        {/* User Location Marker */}
        {userLocation && layers.users && (
          <Marker
            position={[userLocation.lat, userLocation.lng]}
            icon={L.divIcon({
              className: 'user-marker',
              html: `
                <div style="
                  width: 30px;
                  height: 30px;
                  background-color: #00ff00;
                  border: 3px solid white;
                  border-radius: 50%;
                  display: flex;
                  align-items: center;
                  justify-content: center;
                  color: white;
                  font-weight: bold;
                  font-size: 14px;
                  box-shadow: 0 2px 4px rgba(0,0,0,0.3);
                ">
                  👤
                </div>
              `,
              iconSize: [30, 30],
              iconAnchor: [15, 15]
            })}
          >
            <Popup>
              <div>
                <h3 className="font-semibold">Your Location</h3>
                <p>Lat: {userLocation.lat.toFixed(4)}</p>
                <p>Lng: {userLocation.lng.toFixed(4)}</p>
                {userLocation.accuracy && (
                  <p>Accuracy: ±{userLocation.accuracy.toFixed(0)}m</p>
                )}
              </div>
            </Popup>
          </Marker>
        )}

        {/* Disaster Alerts */}
        {layers.alerts && alerts.map((alert) => (
          <Marker
            key={alert.id}
            position={[alert.location.lat, alert.location.lng]}
            icon={createCustomIcon(alert.type, alert.severity)}
          >
            <Popup>
              <div className="min-w-64">
                <h3 className="font-semibold text-lg">{alert.title}</h3>
                <p className="text-sm text-gray-600 mb-2">{alert.description}</p>
                <div className="space-y-1 text-sm">
                  <p><strong>Type:</strong> {alert.type}</p>
                  <p><strong>Severity:</strong> {alert.severity}</p>
                  <p><strong>Location:</strong> {alert.location.address}</p>
                  <p><strong>Source:</strong> {alert.source}</p>
                  <p><strong>Credibility:</strong> {alert.credibility.score.toFixed(2)}</p>
                  {alert.credibility.isVerified && (
                    <span className="inline-block bg-green-100 text-green-800 px-2 py-1 rounded text-xs">
                      ✓ Verified
                    </span>
                  )}
                  {alert.emergencyContacts && (
                    <div className="mt-2">
                      <p className="font-semibold">Emergency Contacts:</p>
                      {alert.emergencyContacts.map((contact, index) => (
                        <p key={index} className="text-blue-600">{contact}</p>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            </Popup>
          </Marker>
        ))}

        {/* Disaster Reports */}
        {layers.reports && reports.map((report) => (
          <Marker
            key={report.id}
            position={[report.location.lat, report.location.lng]}
            icon={createCustomIcon(report.type, report.severity)}
          >
            <Popup>
              <div className="min-w-64">
                <h3 className="font-semibold text-lg">{report.title}</h3>
                <p className="text-sm text-gray-600 mb-2">{report.description}</p>
                <div className="space-y-1 text-sm">
                  <p><strong>Type:</strong> {report.type}</p>
                  <p><strong>Severity:</strong> {report.severity}</p>
                  <p><strong>Location:</strong> {report.location.address}</p>
                  <p><strong>Source:</strong> {report.source}</p>
                  {report.user && (
                    <p><strong>Reporter:</strong> {report.user.name}</p>
                  )}
                  <p><strong>AI Confidence:</strong> {report.aiAnalysis.confidence.toFixed(2)}</p>
                  {report.verified && (
                    <span className="inline-block bg-green-100 text-green-800 px-2 py-1 rounded text-xs">
                      ✓ Verified
                    </span>
                  )}
                </div>
              </div>
            </Popup>
          </Marker>
        ))}

        {/* SOS Alerts */}
        {layers.sos && sosAlerts.map((alert) => (
          <Marker
            key={alert.id}
            position={[alert.location.lat, alert.location.lng]}
            icon={createSOSIcon()}
          >
            <Popup>
              <div className="min-w-64">
                <h3 className="font-semibold text-lg text-red-600">🚨 SOS Alert</h3>
                <p className="text-sm text-gray-600 mb-2">{alert.message}</p>
                <div className="space-y-1 text-sm">
                  <p><strong>Emergency Type:</strong> {alert.emergencyType}</p>
                  <p><strong>Location:</strong> {alert.location.address}</p>
                  <p><strong>Status:</strong> {alert.status}</p>
                  <p><strong>Time:</strong> {new Date(alert.timestamp).toLocaleString()}</p>
                  {alert.responders.length > 0 && (
                    <p><strong>Responders:</strong> {alert.responders.length}</p>
                  )}
                </div>
              </div>
            </Popup>
          </Marker>
        ))}

        {/* Affected Area Circles */}
        {layers.alerts && alerts.map((alert) => (
          <Circle
            key={`circle-${alert.id}`}
            center={[alert.location.lat, alert.location.lng]}
            radius={alert.affectedRadius * 1000} // Convert km to meters
            pathOptions={{
              color: alert.severity === 'critical' ? '#ff0000' : 
                     alert.severity === 'high' ? '#ff6600' : 
                     alert.severity === 'medium' ? '#ffcc00' : '#00ff00',
              fillColor: alert.severity === 'critical' ? '#ff0000' : 
                        alert.severity === 'high' ? '#ff6600' : 
                        alert.severity === 'medium' ? '#ffcc00' : '#00ff00',
              fillOpacity: 0.2,
              weight: 2
            }}
          />
        ))}
      </MapContainer>

      {/* Map Settings */}
      <div className="absolute bottom-4 left-4 z-[1000] bg-white rounded-lg shadow-lg p-4">
        <h3 className="font-semibold mb-2">Map Settings</h3>
        <div className="space-y-2">
          <div>
            <label className="block text-sm font-medium">Map Type</label>
            <select
              value={settings.mapType}
              onChange={(e) => setSettings(prev => ({ ...prev, mapType: e.target.value as any }))}
              className="mt-1 block w-full px-3 py-1 border border-gray-300 rounded-md text-sm"
            >
              <option value="default">Default</option>
              <option value="satellite">Satellite</option>
              <option value="terrain">Terrain</option>
            </select>
          </div>
          <label className="flex items-center space-x-2">
            <input
              type="checkbox"
              checked={settings.darkMode}
              onChange={(e) => setSettings(prev => ({ ...prev, darkMode: e.target.checked }))}
              className="rounded"
            />
            <span className="text-sm">Dark Mode</span>
          </label>
          <label className="flex items-center space-x-2">
            <input
              type="checkbox"
              checked={settings.showHeatmap}
              onChange={(e) => setSettings(prev => ({ ...prev, showHeatmap: e.target.checked }))}
              className="rounded"
            />
            <span className="text-sm">Show Heatmap</span>
          </label>
        </div>
      </div>
    </div>
  )
}

export default DisasterMapComponent 