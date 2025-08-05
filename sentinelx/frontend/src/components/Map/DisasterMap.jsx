import React, { useEffect, useRef, useState, useCallback } from 'react';
import { MapContainer, TileLayer, Marker, Popup, Circle, useMap, useMapEvents } from 'react-leaflet';
import { motion, AnimatePresence } from 'framer-motion';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';
import 'leaflet.heat';
import {
  ExclamationTriangleIcon,
  MapPinIcon,
  EyeIcon,
  EyeSlashIcon,
  MagnifyingGlassIcon,
  AdjustmentsHorizontalIcon,
  InformationCircleIcon
} from '@heroicons/react/24/outline';

// Hooks
import { useGeolocation } from '../../hooks/useGeolocation';

// Utils
import { classNames, getDisasterTypeInfo, formatDistance } from '../../utils/helpers';

// Fix Leaflet default icon issue
delete L.Icon.Default.prototype._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-icon-2x.png',
  iconUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-icon.png',
  shadowUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/images/marker-shadow.png',
});

// Custom disaster icons
const createDisasterIcon = (type, severity = 'medium') => {
  const typeInfo = getDisasterTypeInfo(type);
  const color = severity === 'critical' ? '#dc2626' : 
                severity === 'high' ? '#ea580c' :
                severity === 'medium' ? '#d97706' : '#16a34a';
  
  return L.divIcon({
    html: `
      <div class="disaster-marker" style="background-color: ${color};">
        <span style="font-size: 16px;">${typeInfo.icon}</span>
      </div>
    `,
    className: 'custom-disaster-icon',
    iconSize: [30, 30],
    iconAnchor: [15, 15],
    popupAnchor: [0, -15]
  });
};

// User location icon
const userLocationIcon = L.divIcon({
  html: `
    <div class="user-location-marker">
      <div class="pulse"></div>
      <div class="dot"></div>
    </div>
  `,
  className: 'custom-user-icon',
  iconSize: [20, 20],
  iconAnchor: [10, 10]
});

// Report icon
const reportIcon = L.divIcon({
  html: `
    <div class="report-marker">
      <svg width="20" height="20" fill="currentColor" viewBox="0 0 20 20">
        <path fill-rule="evenodd" d="M8.485 2.495c.673-1.167 2.357-1.167 3.03 0l6.28 10.875c.673 1.167-.17 2.625-1.516 2.625H3.72c-1.345 0-2.189-1.458-1.515-2.625L8.485 2.495zM10 5a.75.75 0 01.75.75v3.5a.75.75 0 01-1.5 0v-3.5A.75.75 0 0110 5zm0 9a1 1 0 100-2 1 1 0 000 2z" clip-rule="evenodd" />
      </svg>
    </div>
  `,
  className: 'custom-report-icon',
  iconSize: [24, 24],
  iconAnchor: [12, 12],
  popupAnchor: [0, -12]
});

const DisasterMap = ({ className = "" }) => {
  const [map, setMap] = useState(null);
  const [disasters, setDisasters] = useState([]);
  const [reports, setReports] = useState([]);
  const [weatherData, setWeatherData] = useState([]);
  const [layersVisible, setLayersVisible] = useState({
    disasters: true,
    reports: true,
    weather: true,
    heatmap: false,
    userLocation: true
  });
  const [selectedDisaster, setSelectedDisaster] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  const [mapCenter, setMapCenter] = useState([37.7749, -122.4194]); // Default to San Francisco
  const [mapZoom, setMapZoom] = useState(10);
  
  const { location, accuracy } = useGeolocation();

  // Mock data - in real app this would come from APIs
  const mockDisasters = [
    {
      id: 'disaster-1',
      type: 'flood',
      severity: 'critical',
      location: [37.7849, -122.4094],
      title: 'Severe Flooding in SOMA District',
      description: 'Major flooding reported in South of Market area. Water levels rising rapidly.',
      affectedRadius: 2000,
      timestamp: new Date(Date.now() - 1000 * 60 * 30), // 30 minutes ago
      confidence: 0.95,
      source: 'Emergency Services'
    },
    {
      id: 'disaster-2',  
      type: 'heatwave',
      severity: 'high',
      location: [37.7649, -122.4294],
      title: 'Extreme Heat Advisory',
      description: 'Temperatures expected to reach 105°F. Cooling centers open.',
      affectedRadius: 5000,
      timestamp: new Date(Date.now() - 1000 * 60 * 60 * 2), // 2 hours ago
      confidence: 0.88,
      source: 'Weather Service'
    },
    {
      id: 'disaster-3',
      type: 'earthquake',
      severity: 'medium', 
      location: [37.7549, -122.4494],
      title: 'Seismic Activity Detected',
      description: 'Minor earthquake (3.2 magnitude) recorded. No immediate damage reported.',
      affectedRadius: 10000,
      timestamp: new Date(Date.now() - 1000 * 60 * 60 * 6), // 6 hours ago
      confidence: 0.92,
      source: 'USGS'
    }
  ];

  const mockReports = [
    {
      id: 'report-1',
      type: 'flood',
      location: [37.7899, -122.4044],
      title: 'Water on Street',
      description: 'Knee-deep water blocking traffic on 3rd Street',
      timestamp: new Date(Date.now() - 1000 * 60 * 15),
      verified: true,
      confidence: 0.85,
      upvotes: 12,
      reporter: 'CitizenReporter123'
    },
    {
      id: 'report-2',
      type: 'wildfire',
      location: [37.7749, -122.4594],
      title: 'Smoke Visible',
      description: 'Large plume of smoke seen from Presidio area',
      timestamp: new Date(Date.now() - 1000 * 60 * 45),
      verified: false,
      confidence: 0.67,
      upvotes: 5,
      reporter: 'WitnessUser'
    }
  ];

  // Update map center when user location changes
  useEffect(() => {
    if (location && map) {
      setMapCenter([location.lat, location.lng]);
      map.setView([location.lat, location.lng], mapZoom);
    }
  }, [location, map, mapZoom]);

  // Load mock data
  useEffect(() => {
    const loadData = async () => {
      setIsLoading(true);
      
      // Simulate API calls
      await new Promise(resolve => setTimeout(resolve, 1000));
      
      setDisasters(mockDisasters);
      setReports(mockReports);
      setIsLoading(false);
    };

    loadData();
  }, []);

  // Map event handlers
  const MapEvents = () => {
    useMapEvents({
      click: (e) => {
        setSelectedDisaster(null);
      },
      zoomend: (e) => {
        setMapZoom(e.target.getZoom());
      }
    });
    return null;
  };

  const toggleLayer = (layerName) => {
    setLayersVisible(prev => ({
      ...prev,
      [layerName]: !prev[layerName]
    }));
  };

  const handleDisasterClick = (disaster) => {
    setSelectedDisaster(disaster);
    if (map) {
      map.setView(disaster.location, Math.max(mapZoom, 13));
    }
  };

  return (
    <div className={classNames("relative h-full w-full", className)}>
      {/* Map Controls */}
      <div className="absolute top-4 right-4 z-[1000] space-y-2">
        {/* Layer Controls */}
        <div className="bg-white rounded-lg shadow-lg p-3">
          <h3 className="text-sm font-semibold text-gray-900 mb-2">Map Layers</h3>
          <div className="space-y-2">
            {Object.entries(layersVisible).map(([layer, visible]) => (
              <label key={layer} className="flex items-center space-x-2 cursor-pointer">
                <input
                  type="checkbox"
                  checked={visible}
                  onChange={() => toggleLayer(layer)}
                  className="rounded border-gray-300 text-blue-600 focus:ring-blue-500"
                />
                <span className="text-sm text-gray-700 capitalize">
                  {layer.replace(/([A-Z])/g, ' $1').toLowerCase()}
                </span>
              </label>
            ))}
          </div>
        </div>

        {/* Map Info */}
        <div className="bg-white rounded-lg shadow-lg p-3">
          <div className="flex items-center space-x-2 text-sm text-gray-600">
            <InformationCircleIcon className="h-4 w-4" />
            <span>Zoom: {mapZoom}</span>
          </div>
          {location && (
            <div className="text-xs text-gray-500 mt-1">
              GPS: {accuracy ? `±${Math.round(accuracy)}m` : 'Available'}
            </div>
          )}
        </div>
      </div>

      {/* Disaster Info Panel */}
      <AnimatePresence>
        {selectedDisaster && (
          <motion.div
            initial={{ x: -300, opacity: 0 }}
            animate={{ x: 0, opacity: 1 }}
            exit={{ x: -300, opacity: 0 }}
            className="absolute top-4 left-4 z-[1000] w-80 bg-white rounded-lg shadow-xl p-4"
          >
            <div className="flex items-start justify-between mb-3">
              <div className="flex items-center space-x-2">
                <div className="flex-shrink-0">
                  <span className="text-2xl">
                    {getDisasterTypeInfo(selectedDisaster.type).icon}
                  </span>
                </div>
                <div>
                  <h3 className="font-semibold text-gray-900">
                    {selectedDisaster.title}
                  </h3>
                  <p className="text-sm text-gray-600">
                    {selectedDisaster.severity.toUpperCase()} • {selectedDisaster.source}
                  </p>
                </div>
              </div>
              <button
                onClick={() => setSelectedDisaster(null)}
                className="text-gray-400 hover:text-gray-600"
              >
                <svg className="h-5 w-5" fill="currentColor" viewBox="0 0 20 20">
                  <path fillRule="evenodd" d="M4.293 4.293a1 1 0 011.414 0L10 8.586l4.293-4.293a1 1 0 111.414 1.414L11.414 10l4.293 4.293a1 1 0 01-1.414 1.414L10 11.414l-4.293 4.293a1 1 0 01-1.414-1.414L8.586 10 4.293 5.707a1 1 0 010-1.414z" clipRule="evenodd" />
                </svg>
              </button>
            </div>
            
            <p className="text-sm text-gray-700 mb-3">
              {selectedDisaster.description}
            </p>
            
            <div className="grid grid-cols-2 gap-3 text-xs text-gray-600 mb-3">
              <div>
                <span className="font-medium">Confidence:</span>
                <div className="mt-1">
                  <div className="w-full bg-gray-200 rounded-full h-2">
                    <div 
                      className="bg-blue-600 h-2 rounded-full"
                      style={{ width: `${selectedDisaster.confidence * 100}%` }}
                    />
                  </div>
                  <span className="text-xs">{Math.round(selectedDisaster.confidence * 100)}%</span>
                </div>
              </div>
              <div>
                <span className="font-medium">Affected Area:</span>
                <p>{formatDistance(selectedDisaster.affectedRadius)} radius</p>
              </div>
            </div>
            
            <div className="flex space-x-2">
              <button className="flex-1 bg-blue-600 text-white text-sm py-2 px-3 rounded-md hover:bg-blue-700 transition-colors">
                View Details
              </button>
              <button className="flex-1 bg-gray-100 text-gray-700 text-sm py-2 px-3 rounded-md hover:bg-gray-200 transition-colors">
                Get Directions
              </button>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Loading Overlay */}
      {isLoading && (
        <div className="absolute inset-0 bg-white bg-opacity-75 flex items-center justify-center z-[1000]">
          <div className="text-center">
            <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto mb-4"></div>
            <p className="text-gray-600">Loading disaster data...</p>
          </div>
        </div>
      )}

      {/* Map Container */}
      <MapContainer
        center={mapCenter}
        zoom={mapZoom}
        className="h-full w-full z-0"
        whenCreated={setMap}
      >
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        
        <MapEvents />

        {/* User Location */}
        {layersVisible.userLocation && location && (
          <>
            <Marker position={[location.lat, location.lng]} icon={userLocationIcon}>
              <Popup>
                <div className="text-center">
                  <p className="font-semibold">Your Location</p>
                  {accuracy && (
                    <p className="text-sm text-gray-600">
                      Accuracy: ±{Math.round(accuracy)}m
                    </p>
                  )}
                </div>
              </Popup>
            </Marker>
            
            {accuracy && (
              <Circle
                center={[location.lat, location.lng]}
                radius={accuracy}
                pathOptions={{
                  color: '#3b82f6',
                  fillColor: '#3b82f6',
                  fillOpacity: 0.1,
                  weight: 2
                }}
              />
            )}
          </>
        )}

        {/* Disaster Markers */}
        {layersVisible.disasters && disasters.map((disaster) => (
          <React.Fragment key={disaster.id}>
            <Marker
              position={disaster.location}
              icon={createDisasterIcon(disaster.type, disaster.severity)}
              eventHandlers={{
                click: () => handleDisasterClick(disaster)
              }}
            >
              <Popup>
                <div className="min-w-48">
                  <div className="flex items-center space-x-2 mb-2">
                    <span className="text-lg">
                      {getDisasterTypeInfo(disaster.type).icon}
                    </span>
                    <div>
                      <h3 className="font-semibold">{disaster.title}</h3>
                      <p className="text-sm text-gray-600">
                        {disaster.severity.toUpperCase()}
                      </p>
                    </div>
                  </div>
                  <p className="text-sm mb-2">{disaster.description}</p>
                  <button
                    onClick={() => handleDisasterClick(disaster)}
                    className="w-full bg-blue-600 text-white text-sm py-1 px-2 rounded hover:bg-blue-700"
                  >
                    View Details
                  </button>
                </div>
              </Popup>
            </Marker>
            
            {/* Affected Area Circle */}
            <Circle
              center={disaster.location}
              radius={disaster.affectedRadius}
              pathOptions={{
                color: disaster.severity === 'critical' ? '#dc2626' : 
                       disaster.severity === 'high' ? '#ea580c' : '#d97706',
                fillColor: disaster.severity === 'critical' ? '#dc2626' : 
                          disaster.severity === 'high' ? '#ea580c' : '#d97706',
                fillOpacity: 0.1,
                weight: 2,
                dashArray: '5, 5'
              }}
            />
          </React.Fragment>
        ))}

        {/* Community Reports */}
        {layersVisible.reports && reports.map((report) => (
          <Marker
            key={report.id}
            position={report.location}
            icon={reportIcon}
          >
            <Popup>
              <div className="min-w-48">
                <div className="flex items-center justify-between mb-2">
                  <h3 className="font-semibold">{report.title}</h3>
                  {report.verified && (
                    <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-medium bg-green-100 text-green-800">
                      Verified
                    </span>
                  )}
                </div>
                <p className="text-sm mb-2">{report.description}</p>
                <div className="text-xs text-gray-600 mb-2">
                  <p>By: {report.reporter}</p>
                  <p>Confidence: {Math.round(report.confidence * 100)}%</p>
                  <p>Upvotes: {report.upvotes}</p>
                </div>
                <button className="w-full bg-gray-100 text-gray-700 text-sm py-1 px-2 rounded hover:bg-gray-200">
                  View Report
                </button>
              </div>
            </Popup>
          </Marker>
        ))}
      </MapContainer>

      {/* Custom CSS for markers */}
      <style jsx>{`
        .disaster-marker {
          width: 30px;
          height: 30px;
          border-radius: 50%;
          display: flex;
          align-items: center;
          justify-content: center;
          border: 2px solid white;
          box-shadow: 0 2px 6px rgba(0,0,0,0.3);
        }
        
        .user-location-marker {
          position: relative;
          width: 20px;
          height: 20px;
        }
        
        .user-location-marker .dot {
          position: absolute;
          top: 50%;
          left: 50%;
          width: 8px;
          height: 8px;
          background-color: #3b82f6;
          border: 2px solid white;
          border-radius: 50%;
          transform: translate(-50%, -50%);
          box-shadow: 0 1px 3px rgba(0,0,0,0.3);
        }
        
        .user-location-marker .pulse {
          position: absolute;
          top: 50%;
          left: 50%;
          width: 20px;
          height: 20px;
          background-color: #3b82f6;
          border-radius: 50%;
          opacity: 0.3;
          transform: translate(-50%, -50%);
          animation: pulse 2s infinite;
        }
        
        @keyframes pulse {
          0% {
            transform: translate(-50%, -50%) scale(0.8);
            opacity: 0.7;
          }
          50% {
            transform: translate(-50%, -50%) scale(1.2);
            opacity: 0.3;
          }
          100% {
            transform: translate(-50%, -50%) scale(1.6);
            opacity: 0;
          }
        }
        
        .report-marker {
          width: 24px;
          height: 24px;
          background-color: #f59e0b;
          border-radius: 4px;
          display: flex;
          align-items: center;
          justify-content: center;
          color: white;
          border: 2px solid white;
          box-shadow: 0 2px 4px rgba(0,0,0,0.2);
        }
      `}</style>
    </div>
  );
};

export default DisasterMap;