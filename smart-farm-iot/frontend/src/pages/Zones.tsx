import React from 'react';
import { useQuery } from 'react-query';
import { Map, Thermometer, Droplets, Activity, Zap, AlertTriangle } from 'lucide-react';
import apiService from '../services/api';
import LoadingSpinner from '../components/LoadingSpinner';
import ErrorMessage from '../components/ErrorMessage';

const Zones: React.FC = () => {
  const { data: zones, isLoading: zonesLoading, error: zonesError } = useQuery(
    'zones',
    apiService.getZones
  );

  const { data: latestData, isLoading: dataLoading } = useQuery(
    'latest-sensor-data',
    () => apiService.getLatestSensorData(),
    { refetchInterval: 30000 }
  );

  const { data: alerts } = useQuery(
    'active-alerts',
    () => apiService.getAlerts(true),
    { refetchInterval: 10000 }
  );

  if (zonesLoading || dataLoading) return <LoadingSpinner />;
  if (zonesError) return <ErrorMessage message="Failed to load zones data" />;

  const getZoneAlerts = (zoneId: string) => {
    return alerts?.filter(alert => alert.zone_id === zoneId) || [];
  };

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

  const ZoneCard: React.FC<{ zone: any }> = ({ zone }) => {
    const zoneData = latestData?.[zone.id];
    const zoneAlerts = getZoneAlerts(zone.id);
    
    const temperature = zoneData?.temperature?.value || 0;
    const humidity = zoneData?.humidity?.value || 0;
    const soilMoisture = zoneData?.soil_moisture?.value || 0;
    const ph = zoneData?.ph?.value || 0;
    const lightIntensity = zoneData?.light_intensity?.value || 0;

    return (
      <div className="bg-white overflow-hidden shadow rounded-lg">
        <div className="px-4 py-5 sm:p-6">
          <div className="flex items-center justify-between mb-4">
            <div className="flex items-center">
              <Map className="h-8 w-8 text-green-500 mr-3" />
              <div>
                <h3 className="text-lg font-medium text-gray-900">{zone.name}</h3>
                <p className="text-sm text-gray-500">{zone.description}</p>
                <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-green-100 text-green-800 mt-1">
                  {zone.crop_type}
                </span>
              </div>
            </div>
            
            {zoneAlerts.length > 0 && (
              <div className="flex items-center text-red-500">
                <AlertTriangle className="h-5 w-5 mr-1" />
                <span className="text-sm font-medium">{zoneAlerts.length}</span>
              </div>
            )}
          </div>

          <div className="grid grid-cols-2 lg:grid-cols-3 gap-4">
            <div className="flex items-center">
              <Thermometer className="h-5 w-5 text-red-400 mr-2" />
              <div>
                <p className="text-xs text-gray-500">Temperature</p>
                <p className={`text-sm font-semibold ${getStatusColor(temperature, 'temperature')}`}>
                  {temperature.toFixed(1)}°C
                </p>
              </div>
            </div>
            
            <div className="flex items-center">
              <Droplets className="h-5 w-5 text-blue-400 mr-2" />
              <div>
                <p className="text-xs text-gray-500">Humidity</p>
                <p className={`text-sm font-semibold ${getStatusColor(humidity, 'humidity')}`}>
                  {humidity.toFixed(1)}%
                </p>
              </div>
            </div>
            
            <div className="flex items-center">
              <Activity className="h-5 w-5 text-green-400 mr-2" />
              <div>
                <p className="text-xs text-gray-500">Soil Moisture</p>
                <p className={`text-sm font-semibold ${getStatusColor(soilMoisture, 'soil_moisture')}`}>
                  {soilMoisture.toFixed(1)}%
                </p>
              </div>
            </div>
            
            <div className="flex items-center">
              <Zap className="h-5 w-5 text-purple-400 mr-2" />
              <div>
                <p className="text-xs text-gray-500">pH Level</p>
                <p className={`text-sm font-semibold ${getStatusColor(ph, 'ph')}`}>
                  {ph.toFixed(1)}
                </p>
              </div>
            </div>
            
            <div className="flex items-center lg:col-span-2">
              <div className="h-5 w-5 bg-yellow-400 rounded mr-2" />
              <div>
                <p className="text-xs text-gray-500">Light Intensity</p>
                <p className="text-sm font-semibold text-gray-700">
                  {lightIntensity.toLocaleString()} lux
                </p>
              </div>
            </div>
          </div>

          {zoneAlerts.length > 0 && (
            <div className="mt-4 pt-4 border-t border-gray-200">
              <h4 className="text-sm font-medium text-gray-900 mb-2">Active Alerts</h4>
              <div className="space-y-2">
                {zoneAlerts.slice(0, 3).map((alert) => (
                  <div
                    key={alert.id}
                    className={`p-2 rounded text-sm ${
                      alert.severity === 'critical' 
                        ? 'bg-red-50 text-red-700 border border-red-200'
                        : alert.severity === 'warning'
                        ? 'bg-yellow-50 text-yellow-700 border border-yellow-200'
                        : 'bg-blue-50 text-blue-700 border border-blue-200'
                    }`}
                  >
                    {alert.message}
                  </div>
                ))}
              </div>
            </div>
          )}

          <div className="mt-4 pt-4 border-t border-gray-200">
            <div className="flex justify-between text-xs text-gray-500">
              <span>Last updated:</span>
              <span>
                {zoneData?.temperature?.timestamp 
                  ? new Date(zoneData.temperature.timestamp).toLocaleTimeString()
                  : 'No data'
                }
              </span>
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
        <h1 className="text-2xl font-bold text-gray-900">Farm Zones</h1>
        <p className="mt-1 text-sm text-gray-500">
          Monitor individual zones and their environmental conditions
        </p>
      </div>

      {/* Zone Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {zones?.map((zone) => (
          <ZoneCard key={zone.id} zone={zone} />
        ))}
      </div>

      {/* Summary Stats */}
      <div className="bg-white shadow rounded-lg p-6">
        <h3 className="text-lg font-medium text-gray-900 mb-4">Zone Summary</h3>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <div className="text-center">
            <div className="text-2xl font-bold text-green-600">{zones?.length || 0}</div>
            <div className="text-sm text-gray-500">Total Zones</div>
          </div>
          <div className="text-center">
            <div className="text-2xl font-bold text-blue-600">
              {latestData ? Object.keys(latestData).length : 0}
            </div>
            <div className="text-sm text-gray-500">Active Zones</div>
          </div>
          <div className="text-center">
            <div className="text-2xl font-bold text-red-600">
              {alerts?.length || 0}
            </div>
            <div className="text-sm text-gray-500">Active Alerts</div>
          </div>
          <div className="text-center">
            <div className="text-2xl font-bold text-purple-600">
              {zones?.reduce((acc, zone) => {
                const crops = new Set();
                zones.forEach(z => z.crop_type && crops.add(z.crop_type));
                return crops.size;
              }, 0) || 0}
            </div>
            <div className="text-sm text-gray-500">Crop Types</div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default Zones;