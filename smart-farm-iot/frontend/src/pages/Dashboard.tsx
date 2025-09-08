import React from 'react';
import { useQuery } from 'react-query';
import {
  Thermometer,
  Droplets,
  Sun,
  Activity,
  AlertTriangle,
  CheckCircle,
  XCircle,
  Zap
} from 'lucide-react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, AreaChart, Area } from 'recharts';
import { api } from '../services/api';
import LoadingSpinner from '../components/LoadingSpinner';
import ErrorMessage from '../components/ErrorMessage';

const Dashboard: React.FC = () => {
  const { data: latestData, isLoading: latestLoading, error: latestError } = useQuery(
    'latest-sensor-data',
    () => api.getLatestSensorData(),
    { refetchInterval: 30000 }
  );

  const { data: alerts, isLoading: alertsLoading } = useQuery(
    'active-alerts',
    () => api.getAlerts(true),
    { refetchInterval: 10000 }
  );

  const { data: zones } = useQuery('zones', api.getZones);

  const { data: recentData } = useQuery(
    'recent-sensor-data',
    () => api.getSensorData({ hours: 6 }),
    { refetchInterval: 60000 }
  );

  if (latestLoading) return <LoadingSpinner />;
  if (latestError) return <ErrorMessage message="Failed to load dashboard data" />;

  const getZoneStats = () => {
    if (!latestData || !zones) return { total: 0, online: 0, alerts: 0 };
    
    const total = zones.length;
    const online = Object.keys(latestData).length;
    const alertCount = alerts?.length || 0;
    
    return { total, online, alerts: alertCount };
  };

  const stats = getZoneStats();

  const getAverageValue = (sensorType: string) => {
    if (!latestData) return 0;
    
    const values = Object.values(latestData)
      .map((zoneData: any) => zoneData[sensorType]?.value)
      .filter(v => v !== undefined);
    
    if (values.length === 0) return 0;
    return values.reduce((sum, val) => sum + val, 0) / values.length;
  };

  const formatChartData = (sensorType: string) => {
    if (!recentData) return [];
    
    const filtered = recentData
      .filter(d => d.sensor_type === sensorType)
      .sort((a, b) => new Date(a.timestamp).getTime() - new Date(b.timestamp).getTime())
      .slice(-20); // Last 20 readings
    
    return filtered.map(d => ({
      time: new Date(d.timestamp).toLocaleTimeString('en-US', { 
        hour: '2-digit', 
        minute: '2-digit' 
      }),
      value: d.value,
      zone: d.zone_id
    }));
  };

  const StatCard: React.FC<{
    title: string;
    value: string | number;
    icon: React.ReactNode;
    color: string;
    change?: string;
  }> = ({ title, value, icon, color, change }) => (
    <div className="bg-white overflow-hidden shadow rounded-lg">
      <div className="p-5">
        <div className="flex items-center">
          <div className="flex-shrink-0">
            <div className={`p-3 rounded-md ${color}`}>
              {icon}
            </div>
          </div>
          <div className="ml-5 w-0 flex-1">
            <dl>
              <dt className="text-sm font-medium text-gray-500 truncate">{title}</dt>
              <dd className="flex items-baseline">
                <div className="text-2xl font-semibold text-gray-900">{value}</div>
                {change && (
                  <div className="ml-2 flex items-baseline text-sm font-semibold text-green-600">
                    {change}
                  </div>
                )}
              </dd>
            </dl>
          </div>
        </div>
      </div>
    </div>
  );

  const ZoneCard: React.FC<{ zoneId: string; zoneData: any; zoneName: string }> = ({ 
    zoneId, 
    zoneData, 
    zoneName 
  }) => {
    const temperature = zoneData?.temperature?.value || 0;
    const humidity = zoneData?.humidity?.value || 0;
    const soilMoisture = zoneData?.soil_moisture?.value || 0;
    const ph = zoneData?.ph?.value || 0;

    const getStatusColor = (value: number, type: string) => {
      const thresholds = {
        temperature: { min: 15, max: 30 },
        humidity: { min: 40, max: 80 },
        soil_moisture: { min: 30, max: 70 },
        ph: { min: 6.0, max: 7.5 }
      };

      const threshold = thresholds[type as keyof typeof thresholds];
      if (!threshold) return 'text-gray-500';

      if (value >= threshold.min && value <= threshold.max) {
        return 'text-green-500';
      } else if (value < threshold.min * 0.8 || value > threshold.max * 1.2) {
        return 'text-red-500';
      } else {
        return 'text-yellow-500';
      }
    };

    return (
      <div className="bg-white overflow-hidden shadow rounded-lg">
        <div className="px-4 py-5 sm:p-6">
          <h3 className="text-lg font-medium text-gray-900 mb-4">{zoneName}</h3>
          
          <div className="grid grid-cols-2 gap-4">
            <div className="flex items-center">
              <Thermometer className="h-5 w-5 text-red-400 mr-2" />
              <div>
                <p className="text-sm text-gray-500">Temperature</p>
                <p className={`text-lg font-semibold ${getStatusColor(temperature, 'temperature')}`}>
                  {temperature.toFixed(1)}°C
                </p>
              </div>
            </div>
            
            <div className="flex items-center">
              <Droplets className="h-5 w-5 text-blue-400 mr-2" />
              <div>
                <p className="text-sm text-gray-500">Humidity</p>
                <p className={`text-lg font-semibold ${getStatusColor(humidity, 'humidity')}`}>
                  {humidity.toFixed(1)}%
                </p>
              </div>
            </div>
            
            <div className="flex items-center">
              <Activity className="h-5 w-5 text-green-400 mr-2" />
              <div>
                <p className="text-sm text-gray-500">Soil Moisture</p>
                <p className={`text-lg font-semibold ${getStatusColor(soilMoisture, 'soil_moisture')}`}>
                  {soilMoisture.toFixed(1)}%
                </p>
              </div>
            </div>
            
            <div className="flex items-center">
              <Zap className="h-5 w-5 text-purple-400 mr-2" />
              <div>
                <p className="text-sm text-gray-500">pH Level</p>
                <p className={`text-lg font-semibold ${getStatusColor(ph, 'ph')}`}>
                  {ph.toFixed(1)}
                </p>
              </div>
            </div>
          </div>
        </div>
      </div>
    );
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Farm Dashboard</h1>
        <p className="mt-1 text-sm text-gray-500">
          Monitor your farm's real-time conditions and performance
        </p>
      </div>

      {/* Stats Overview */}
      <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard
          title="Total Zones"
          value={stats.total}
          icon={<Activity className="h-6 w-6 text-white" />}
          color="bg-blue-500"
        />
        <StatCard
          title="Online Zones"
          value={stats.online}
          icon={<CheckCircle className="h-6 w-6 text-white" />}
          color="bg-green-500"
        />
        <StatCard
          title="Active Alerts"
          value={stats.alerts}
          icon={<AlertTriangle className="h-6 w-6 text-white" />}
          color="bg-red-500"
        />
        <StatCard
          title="Avg Temperature"
          value={`${getAverageValue('temperature').toFixed(1)}°C`}
          icon={<Thermometer className="h-6 w-6 text-white" />}
          color="bg-orange-500"
        />
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white p-6 rounded-lg shadow">
          <h3 className="text-lg font-medium text-gray-900 mb-4">Temperature Trends</h3>
          <ResponsiveContainer width="100%" height={300}>
            <LineChart data={formatChartData('temperature')}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="time" />
              <YAxis />
              <Tooltip />
              <Line 
                type="monotone" 
                dataKey="value" 
                stroke="#f59e0b" 
                strokeWidth={2}
                dot={{ fill: '#f59e0b' }}
              />
            </LineChart>
          </ResponsiveContainer>
        </div>

        <div className="bg-white p-6 rounded-lg shadow">
          <h3 className="text-lg font-medium text-gray-900 mb-4">Soil Moisture Trends</h3>
          <ResponsiveContainer width="100%" height={300}>
            <AreaChart data={formatChartData('soil_moisture')}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="time" />
              <YAxis />
              <Tooltip />
              <Area 
                type="monotone" 
                dataKey="value" 
                stroke="#10b981" 
                fill="#10b981" 
                fillOpacity={0.3}
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Zone Cards */}
      <div>
        <h2 className="text-xl font-semibold text-gray-900 mb-4">Zone Status</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {latestData && zones && Object.entries(latestData).map(([zoneId, zoneData]) => {
            const zone = zones.find(z => z.id === zoneId);
            return (
              <ZoneCard
                key={zoneId}
                zoneId={zoneId}
                zoneData={zoneData}
                zoneName={zone?.name || zoneId}
              />
            );
          })}
        </div>
      </div>

      {/* Recent Alerts */}
      {alerts && alerts.length > 0 && (
        <div className="bg-white shadow rounded-lg">
          <div className="px-4 py-5 sm:p-6">
            <h3 className="text-lg font-medium text-gray-900 mb-4">Recent Alerts</h3>
            <div className="space-y-3">
              {alerts.slice(0, 5).map((alert) => (
                <div
                  key={alert.id}
                  className={`p-3 rounded-md border-l-4 ${
                    alert.severity === 'critical' 
                      ? 'bg-red-50 border-red-400'
                      : alert.severity === 'warning'
                      ? 'bg-yellow-50 border-yellow-400'
                      : 'bg-blue-50 border-blue-400'
                  }`}
                >
                  <div className="flex">
                    <AlertTriangle className={`h-5 w-5 ${
                      alert.severity === 'critical' 
                        ? 'text-red-400'
                        : alert.severity === 'warning'
                        ? 'text-yellow-400'
                        : 'text-blue-400'
                    }`} />
                    <div className="ml-3">
                      <p className="text-sm text-gray-900">{alert.message}</p>
                      <p className="text-xs text-gray-500 mt-1">
                        Zone: {alert.zone_id} • {new Date(alert.created_at).toLocaleString()}
                      </p>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default Dashboard;