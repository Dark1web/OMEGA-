import React, { useEffect, useState } from 'react'
import { motion } from 'framer-motion'
import { 
  AlertTriangle, 
  Users, 
  MapPin, 
  TrendingUp,
  Activity,
  Shield,
  Zap,
  Globe,
  Clock,
  CheckCircle,
  XCircle,
  AlertCircle,
  RefreshCw
} from 'lucide-react'
import { useAuthStore } from '@/store/useAuthStore'
import { useAppStore } from '@/store/useAppStore'
import { useDashboardStore, startDashboardAutoRefresh, stopDashboardAutoRefresh } from '@/store/useDashboardStore'

// Chart components (you'll need to install recharts)
import { 
  LineChart, 
  Line, 
  AreaChart, 
  Area, 
  XAxis, 
  YAxis, 
  CartesianGrid, 
  Tooltip, 
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  BarChart,
  Bar
} from 'recharts'

export function DashboardPage() {
  const { profile, user } = useAuthStore()
  const { alerts, loadAlerts, addNotification } = useAppStore()
  const { 
    metrics, 
    alertStats, 
    systemHealth, 
    loading, 
    errors,
    fetchMetrics,
    fetchAlertStats,
    fetchSystemHealth,
    refreshAll,
    connectWebSocket,
    disconnectWebSocket,
    isConnected
  } = useDashboardStore()

  const [isRefreshing, setIsRefreshing] = useState(false)

  // Mock data for charts
  const alertsData = [
    { name: 'Mon', alerts: 4, resolved: 3 },
    { name: 'Tue', alerts: 8, resolved: 6 },
    { name: 'Wed', alerts: 12, resolved: 10 },
    { name: 'Thu', alerts: 6, resolved: 5 },
    { name: 'Fri', alerts: 15, resolved: 12 },
    { name: 'Sat', alerts: 9, resolved: 8 },
    { name: 'Sun', alerts: 7, resolved: 6 }
  ]

  const alertTypeData = [
    { name: 'Flood', value: 35, color: '#3B82F6' },
    { name: 'Fire', value: 25, color: '#EF4444' },
    { name: 'Earthquake', value: 20, color: '#F59E0B' },
    { name: 'Storm', value: 15, color: '#8B5CF6' },
    { name: 'Other', value: 5, color: '#6B7280' }
  ]

  const recentActivity = [
    {
      id: 1,
      type: 'alert',
      title: 'Flood Alert - Mumbai',
      description: 'High water levels detected in coastal areas',
      time: '2 minutes ago',
      severity: 'critical',
      icon: AlertTriangle
    },
    {
      id: 2,
      type: 'report',
      title: 'Community Report Verified',
      description: 'Earthquake report from Delhi confirmed',
      time: '15 minutes ago',
      severity: 'medium',
      icon: CheckCircle
    },
    {
      id: 3,
      type: 'system',
      title: 'ML Model Updated',
      description: 'Misinformation detection model v2.1 deployed',
      time: '1 hour ago',
      severity: 'low',
      icon: Zap
    },
    {
      id: 4,
      type: 'user',
      title: 'New User Registration',
      description: '50 new users joined in the last hour',
      time: '2 hours ago',
      severity: 'low',
      icon: Users
    }
  ]

  // Handle manual refresh
  const handleRefresh = async () => {
    setIsRefreshing(true)
    await refreshAll()
    setIsRefreshing(false)
    addNotification({
      type: 'success',
      title: 'Success',
      message: 'Dashboard data refreshed successfully'
    })
  }

  useEffect(() => {
    // Load initial data
    refreshAll()
    loadAlerts({ is_active: true, limit: 10 })
    
    // Start auto-refresh
    startDashboardAutoRefresh()
    
    // Connect WebSocket if user is available
    if (user?.id) {
      connectWebSocket(user.id)
    }
    
    // Cleanup
    return () => {
      stopDashboardAutoRefresh()
      disconnectWebSocket()
    }
  }, [user?.id, loadAlerts, refreshAll, connectWebSocket, disconnectWebSocket])

  // Use backend data or fallback to demo data
  const stats = {
    activeAlerts: metrics?.active_alerts || 12,
    totalUsers: metrics?.total_users || 1248,
    reportsToday: metrics?.total_reports || 34,
    systemHealth: systemHealth?.status === 'healthy' ? 98.5 : 
                   systemHealth?.status === 'degraded' ? 85.2 : 45.1
  }

  const getSeverityColor = (severity: string) => {
    switch (severity) {
      case 'critical': return 'text-red-600 bg-red-50 border-red-200'
      case 'high': return 'text-orange-600 bg-orange-50 border-orange-200'
      case 'medium': return 'text-yellow-600 bg-yellow-50 border-yellow-200'
      case 'low': return 'text-blue-600 bg-blue-50 border-blue-200'
      default: return 'text-gray-600 bg-gray-50 border-gray-200'
    }
  }

  const getActivityIcon = (type: string) => {
    switch (type) {
      case 'alert': return AlertTriangle
      case 'report': return CheckCircle
      case 'system': return Zap
      case 'user': return Users
      default: return Activity
    }
  }

  return (
    <div className="space-y-6">
      {/* Welcome Header */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        className="bg-gradient-to-r from-primary to-blue-600 rounded-2xl p-6 text-white"
      >
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-bold mb-2">
              Welcome back, {profile?.first_name || 'User'}!
            </h1>
            <p className="text-blue-100">
              Here's what's happening with disaster monitoring today.
            </p>
          </div>
          <div className="flex items-center space-x-4">
            {/* WebSocket Status */}
            <div className="flex items-center space-x-2">
              <div className={`w-2 h-2 rounded-full ${isConnected ? 'bg-green-400' : 'bg-red-400'}`} />
              <span className="text-sm text-blue-100">
                {isConnected ? 'Live' : 'Offline'}
              </span>
            </div>
            
            {/* Refresh Button */}
            <button
              onClick={handleRefresh}
              disabled={isRefreshing}
              className="flex items-center space-x-2 px-3 py-2 bg-white/20 hover:bg-white/30 rounded-lg transition-colors disabled:opacity-50"
            >
              <RefreshCw className={`h-4 w-4 ${isRefreshing ? 'animate-spin' : ''}`} />
              <span className="text-sm">Refresh</span>
            </button>
            
            <div className="hidden md:block">
              <div className="w-16 h-16 bg-white/20 rounded-full flex items-center justify-center">
                <Shield className="h-8 w-8" />
              </div>
            </div>
          </div>
        </div>
      </motion.div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.1 }}
          className="metric-card"
        >
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-600 dark:text-gray-400">
                Active Alerts
              </p>
              <p className="text-2xl font-bold text-gray-900 dark:text-white">
                {loading.metrics ? (
                  <div className="animate-pulse bg-gray-300 dark:bg-gray-600 h-8 w-16 rounded" />
                ) : (
                  stats.activeAlerts
                )}
              </p>
              <p className="text-sm text-red-600 dark:text-red-400">
                +3 from yesterday
              </p>
            </div>
            <div className="w-12 h-12 bg-red-100 dark:bg-red-900/20 rounded-lg flex items-center justify-center">
              <AlertTriangle className="h-6 w-6 text-red-600 dark:text-red-400" />
            </div>
          </div>
        </motion.div>

        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.2 }}
          className="metric-card"
        >
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-600 dark:text-gray-400">
                Total Users
              </p>
              <p className="text-2xl font-bold text-gray-900 dark:text-white">
                {loading.metrics ? (
                  <div className="animate-pulse bg-gray-300 dark:bg-gray-600 h-8 w-20 rounded" />
                ) : (
                  stats.totalUsers.toLocaleString()
                )}
              </p>
              <p className="text-sm text-green-600 dark:text-green-400">
                +12% this month
              </p>
            </div>
            <div className="w-12 h-12 bg-blue-100 dark:bg-blue-900/20 rounded-lg flex items-center justify-center">
              <Users className="h-6 w-6 text-blue-600 dark:text-blue-400" />
            </div>
          </div>
        </motion.div>

        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.3 }}
          className="metric-card"
        >
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-600 dark:text-gray-400">
                Reports Today
              </p>
              <p className="text-2xl font-bold text-gray-900 dark:text-white">
                {stats.reportsToday}
              </p>
              <p className="text-sm text-green-600 dark:text-green-400">
                +8% from average
              </p>
            </div>
            <div className="w-12 h-12 bg-green-100 dark:bg-green-900/20 rounded-lg flex items-center justify-center">
              <TrendingUp className="h-6 w-6 text-green-600 dark:text-green-400" />
            </div>
          </div>
        </motion.div>

        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.4 }}
          className="metric-card"
        >
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm font-medium text-gray-600 dark:text-gray-400">
                System Health
              </p>
              <p className="text-2xl font-bold text-gray-900 dark:text-white">
                {stats.systemHealth}%
              </p>
              <p className="text-sm text-green-600 dark:text-green-400">
                All systems operational
              </p>
            </div>
            <div className="w-12 h-12 bg-green-100 dark:bg-green-900/20 rounded-lg flex items-center justify-center">
              <Activity className="h-6 w-6 text-green-600 dark:text-green-400" />
            </div>
          </div>
        </motion.div>
      </div>

      {/* Charts Section */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Alerts Timeline */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.5 }}
          className="dashboard-card"
        >
          <div className="flex items-center justify-between mb-6">
            <h3 className="text-lg font-semibold text-gray-900 dark:text-white">
              Alerts This Week
            </h3>
            <div className="flex space-x-2">
              <div className="flex items-center text-sm text-gray-600 dark:text-gray-400">
                <div className="w-3 h-3 bg-primary rounded-full mr-2"></div>
                Alerts
              </div>
              <div className="flex items-center text-sm text-gray-600 dark:text-gray-400">
                <div className="w-3 h-3 bg-green-500 rounded-full mr-2"></div>
                Resolved
              </div>
            </div>
          </div>
          <ResponsiveContainer width="100%" height={300}>
            <AreaChart data={alertsData}>
              <CartesianGrid strokeDasharray="3 3" className="opacity-30" />
              <XAxis dataKey="name" />
              <YAxis />
              <Tooltip />
              <Area 
                type="monotone" 
                dataKey="alerts" 
                stackId="1" 
                stroke="#0ea5e9" 
                fill="#0ea5e9" 
                fillOpacity={0.6}
              />
              <Area 
                type="monotone" 
                dataKey="resolved" 
                stackId="2" 
                stroke="#22c55e" 
                fill="#22c55e" 
                fillOpacity={0.6}
              />
            </AreaChart>
          </ResponsiveContainer>
        </motion.div>

        {/* Alert Types Distribution */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.6 }}
          className="dashboard-card"
        >
          <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-6">
            Alert Types Distribution
          </h3>
          <ResponsiveContainer width="100%" height={300}>
            <PieChart>
              <Pie
                data={alertTypeData}
                cx="50%"
                cy="50%"
                innerRadius={60}
                outerRadius={100}
                paddingAngle={5}
                dataKey="value"
              >
                {alertTypeData.map((entry, index) => (
                  <Cell key={`cell-${index}`} fill={entry.color} />
                ))}
              </Pie>
              <Tooltip />
            </PieChart>
          </ResponsiveContainer>
          <div className="grid grid-cols-2 gap-2 mt-4">
            {alertTypeData.map((item) => (
              <div key={item.name} className="flex items-center">
                <div 
                  className="w-3 h-3 rounded-full mr-2" 
                  style={{ backgroundColor: item.color }}
                ></div>
                <span className="text-sm text-gray-600 dark:text-gray-400">
                  {item.name} ({item.value}%)
                </span>
              </div>
            ))}
          </div>
        </motion.div>
      </div>

      {/* Recent Activity & Quick Actions */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Recent Activity */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.7 }}
          className="lg:col-span-2 dashboard-card"
        >
          <div className="flex items-center justify-between mb-6">
            <h3 className="text-lg font-semibold text-gray-900 dark:text-white">
              Recent Activity
            </h3>
            <button className="text-sm text-primary hover:text-primary/80 transition-colors">
              View All
            </button>
          </div>
          <div className="space-y-4">
            {recentActivity.map((activity) => {
              const IconComponent = activity.icon
              return (
                <div key={activity.id} className="flex items-start space-x-3 p-3 rounded-lg hover:bg-gray-50 dark:hover:bg-gray-800 transition-colors">
                  <div className={`w-8 h-8 rounded-full flex items-center justify-center ${getSeverityColor(activity.severity)}`}>
                    <IconComponent className="h-4 w-4" />
                  </div>
                  <div className="flex-1 min-w-0">
                    <h4 className="text-sm font-medium text-gray-900 dark:text-white">
                      {activity.title}
                    </h4>
                    <p className="text-sm text-gray-600 dark:text-gray-400 mt-1">
                      {activity.description}
                    </p>
                    <p className="text-xs text-gray-500 dark:text-gray-500 mt-1">
                      {activity.time}
                    </p>
                  </div>
                </div>
              )
            })}
          </div>
        </motion.div>

        {/* Quick Actions */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.8 }}
          className="dashboard-card"
        >
          <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-6">
            Quick Actions
          </h3>
          <div className="space-y-3">
            <button className="w-full p-3 bg-red-50 dark:bg-red-900/20 text-red-700 dark:text-red-300 rounded-lg hover:bg-red-100 dark:hover:bg-red-900/30 transition-colors text-left">
              <div className="flex items-center">
                <AlertTriangle className="h-5 w-5 mr-3" />
                <div>
                  <div className="font-medium">Create Alert</div>
                  <div className="text-sm opacity-75">Send emergency alert</div>
                </div>
              </div>
            </button>
            
            <button className="w-full p-3 bg-blue-50 dark:bg-blue-900/20 text-blue-700 dark:text-blue-300 rounded-lg hover:bg-blue-100 dark:hover:bg-blue-900/30 transition-colors text-left">
              <div className="flex items-center">
                <MapPin className="h-5 w-5 mr-3" />
                <div>
                  <div className="font-medium">View Map</div>
                  <div className="text-sm opacity-75">Interactive disaster map</div>
                </div>
              </div>
            </button>
            
            <button className="w-full p-3 bg-green-50 dark:bg-green-900/20 text-green-700 dark:text-green-300 rounded-lg hover:bg-green-100 dark:hover:bg-green-900/30 transition-colors text-left">
              <div className="flex items-center">
                <Globe className="h-5 w-5 mr-3" />
                <div>
                  <div className="font-medium">Broadcast</div>
                  <div className="text-sm opacity-75">Send mass notification</div>
                </div>
              </div>
            </button>
            
            <button className="w-full p-3 bg-purple-50 dark:bg-purple-900/20 text-purple-700 dark:text-purple-300 rounded-lg hover:bg-purple-100 dark:hover:bg-purple-900/30 transition-colors text-left">
              <div className="flex items-center">
                <Zap className="h-5 w-5 mr-3" />
                <div>
                  <div className="font-medium">System Status</div>
                  <div className="text-sm opacity-75">Check system health</div>
                </div>
              </div>
            </button>
          </div>
        </motion.div>
      </div>
    </div>
  )
}

export default DashboardPage