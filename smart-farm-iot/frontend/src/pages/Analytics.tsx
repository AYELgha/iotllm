import React, { useState } from 'react';
import { useQuery } from 'react-query';
import { BarChart3, TrendingUp, Calendar, Download } from 'lucide-react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, AreaChart, Area, BarChart, Bar } from 'recharts';
import apiService from '../services/api';
import LoadingSpinner from '../components/LoadingSpinner';
import ErrorMessage from '../components/ErrorMessage';

const Analytics: React.FC = () => {
  const [selectedZone, setSelectedZone] = useState<string>('');
  const [selectedSensor, setSelectedSensor] = useState<string>('temperature');
  const [timeRange, setTimeRange] = useState<number>(24);

  const { data: zones } = useQuery('zones', apiService.getZones);

  const { data: sensorData, isLoading, error } = useQuery(
    ['sensor-data', selectedZone, selectedSensor, timeRange],
    () => apiService.getSensorData({
      zone_id: selectedZone || undefined,
      sensor_type: selectedSensor,
      hours: timeRange
    }),
    { refetchInterval: 60000 }
  );

  if (isLoading) return <LoadingSpinner />;
  if (error) return <ErrorMessage message="Failed to load analytics data" />;

  const formatChartData = () => {
    if (!sensorData) return [];
    
    return sensorData
      .sort((a, b) => new Date(a.timestamp).getTime() - new Date(b.timestamp).getTime())
      .map(d => ({
        time: new Date(d.timestamp).toLocaleString('en-US', { 
          month: 'short',
          day: 'numeric',
          hour: '2-digit', 
          minute: '2-digit' 
        }),
        value: d.value,
        zone: d.zone_id,
        timestamp: d.timestamp
      }));
  };

  const getAggregatedData = () => {
    if (!sensorData) return [];
    
    const zoneData: Record<string, { values: number[], zone: string }> = {};
    
    sensorData.forEach(d => {
      if (!zoneData[d.zone_id]) {
        zoneData[d.zone_id] = { values: [], zone: d.zone_id };
      }
      zoneData[d.zone_id].values.push(d.value);
    });

    return Object.entries(zoneData).map(([zoneId, data]) => ({
      zone: zones?.find(z => z.id === zoneId)?.name || zoneId,
      average: data.values.reduce((sum, val) => sum + val, 0) / data.values.length,
      min: Math.min(...data.values),
      max: Math.max(...data.values),
      count: data.values.length
    }));
  };

  const getStatistics = () => {
    if (!sensorData || sensorData.length === 0) {
      return { avg: 0, min: 0, max: 0, trend: 'stable' };
    }

    const values = sensorData.map(d => d.value);
    const avg = values.reduce((sum, val) => sum + val, 0) / values.length;
    const min = Math.min(...values);
    const max = Math.max(...values);
    
    // Simple trend calculation
    const firstHalf = values.slice(0, Math.floor(values.length / 2));
    const secondHalf = values.slice(Math.floor(values.length / 2));
    
    const firstAvg = firstHalf.reduce((sum, val) => sum + val, 0) / firstHalf.length;
    const secondAvg = secondHalf.reduce((sum, val) => sum + val, 0) / secondHalf.length;
    
    let trend = 'stable';
    if (secondAvg > firstAvg * 1.05) trend = 'increasing';
    else if (secondAvg < firstAvg * 0.95) trend = 'decreasing';

    return { avg, min, max, trend };
  };

  const stats = getStatistics();
  const chartData = formatChartData();
  const aggregatedData = getAggregatedData();

  const sensorTypes = [
    { value: 'temperature', label: 'Temperature', unit: '°C', color: '#f59e0b' },
    { value: 'humidity', label: 'Humidity', unit: '%', color: '#3b82f6' },
    { value: 'soil_moisture', label: 'Soil Moisture', unit: '%', color: '#10b981' },
    { value: 'ph', label: 'pH Level', unit: 'pH', color: '#8b5cf6' },
    { value: 'light_intensity', label: 'Light Intensity', unit: 'lux', color: '#f59e0b' }
  ];

  const currentSensorConfig = sensorTypes.find(s => s.value === selectedSensor);

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Analytics</h1>
        <p className="mt-1 text-sm text-gray-500">
          Analyze sensor data trends and patterns across your farm
        </p>
      </div>

      {/* Controls */}
      <div className="bg-white shadow rounded-lg p-6">
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Zone
            </label>
            <select
              value={selectedZone}
              onChange={(e) => setSelectedZone(e.target.value)}
              className="w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-green-500 focus:border-green-500"
            >
              <option value="">All Zones</option>
              {zones?.map((zone) => (
                <option key={zone.id} value={zone.id}>
                  {zone.name}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Sensor Type
            </label>
            <select
              value={selectedSensor}
              onChange={(e) => setSelectedSensor(e.target.value)}
              className="w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-green-500 focus:border-green-500"
            >
              {sensorTypes.map((sensor) => (
                <option key={sensor.value} value={sensor.value}>
                  {sensor.label}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              Time Range
            </label>
            <select
              value={timeRange}
              onChange={(e) => setTimeRange(Number(e.target.value))}
              className="w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-green-500 focus:border-green-500"
            >
              <option value={6}>Last 6 hours</option>
              <option value={24}>Last 24 hours</option>
              <option value={72}>Last 3 days</option>
              <option value={168}>Last week</option>
            </select>
          </div>

          <div className="flex items-end">
            <button className="w-full flex items-center justify-center px-4 py-2 border border-gray-300 rounded-md shadow-sm text-sm font-medium text-gray-700 bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-green-500">
              <Download className="h-4 w-4 mr-2" />
              Export
            </button>
          </div>
        </div>
      </div>

      {/* Statistics */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
        <div className="bg-white overflow-hidden shadow rounded-lg">
          <div className="p-5">
            <div className="flex items-center">
              <div className="flex-shrink-0">
                <BarChart3 className="h-6 w-6 text-blue-600" />
              </div>
              <div className="ml-5 w-0 flex-1">
                <dl>
                  <dt className="text-sm font-medium text-gray-500 truncate">Average</dt>
                  <dd className="text-lg font-medium text-gray-900">
                    {stats.avg.toFixed(2)} {currentSensorConfig?.unit}
                  </dd>
                </dl>
              </div>
            </div>
          </div>
        </div>

        <div className="bg-white overflow-hidden shadow rounded-lg">
          <div className="p-5">
            <div className="flex items-center">
              <div className="flex-shrink-0">
                <TrendingUp className="h-6 w-6 text-green-600" />
              </div>
              <div className="ml-5 w-0 flex-1">
                <dl>
                  <dt className="text-sm font-medium text-gray-500 truncate">Trend</dt>
                  <dd className={`text-lg font-medium capitalize ${
                    stats.trend === 'increasing' ? 'text-green-600' :
                    stats.trend === 'decreasing' ? 'text-red-600' : 'text-gray-600'
                  }`}>
                    {stats.trend}
                  </dd>
                </dl>
              </div>
            </div>
          </div>
        </div>

        <div className="bg-white overflow-hidden shadow rounded-lg">
          <div className="p-5">
            <div className="flex items-center">
              <div className="flex-shrink-0">
                <Calendar className="h-6 w-6 text-red-600" />
              </div>
              <div className="ml-5 w-0 flex-1">
                <dl>
                  <dt className="text-sm font-medium text-gray-500 truncate">Minimum</dt>
                  <dd className="text-lg font-medium text-gray-900">
                    {stats.min.toFixed(2)} {currentSensorConfig?.unit}
                  </dd>
                </dl>
              </div>
            </div>
          </div>
        </div>

        <div className="bg-white overflow-hidden shadow rounded-lg">
          <div className="p-5">
            <div className="flex items-center">
              <div className="flex-shrink-0">
                <Calendar className="h-6 w-6 text-orange-600" />
              </div>
              <div className="ml-5 w-0 flex-1">
                <dl>
                  <dt className="text-sm font-medium text-gray-500 truncate">Maximum</dt>
                  <dd className="text-lg font-medium text-gray-900">
                    {stats.max.toFixed(2)} {currentSensorConfig?.unit}
                  </dd>
                </dl>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Time Series Chart */}
        <div className="bg-white p-6 rounded-lg shadow">
          <h3 className="text-lg font-medium text-gray-900 mb-4">
            {currentSensorConfig?.label} Over Time
          </h3>
          <ResponsiveContainer width="100%" height={400}>
            <AreaChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis 
                dataKey="time" 
                tick={{ fontSize: 12 }}
                interval="preserveStartEnd"
              />
              <YAxis />
              <Tooltip 
                labelFormatter={(label) => `Time: ${label}`}
                formatter={(value: any) => [`${value} ${currentSensorConfig?.unit}`, currentSensorConfig?.label]}
              />
              <Area 
                type="monotone" 
                dataKey="value" 
                stroke={currentSensorConfig?.color} 
                fill={currentSensorConfig?.color}
                fillOpacity={0.3}
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>

        {/* Zone Comparison Chart */}
        <div className="bg-white p-6 rounded-lg shadow">
          <h3 className="text-lg font-medium text-gray-900 mb-4">
            Average by Zone
          </h3>
          <ResponsiveContainer width="100%" height={400}>
            <BarChart data={aggregatedData}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="zone" />
              <YAxis />
              <Tooltip 
                formatter={(value: any) => [`${Number(value).toFixed(2)} ${currentSensorConfig?.unit}`, 'Average']}
              />
              <Bar 
                dataKey="average" 
                fill={currentSensorConfig?.color}
                opacity={0.8}
              />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Data Table */}
      {aggregatedData.length > 0 && (
        <div className="bg-white shadow rounded-lg">
          <div className="px-4 py-5 sm:p-6">
            <h3 className="text-lg font-medium text-gray-900 mb-4">Zone Statistics</h3>
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-gray-200">
                <thead className="bg-gray-50">
                  <tr>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Zone
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Average
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Minimum
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Maximum
                    </th>
                    <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                      Data Points
                    </th>
                  </tr>
                </thead>
                <tbody className="bg-white divide-y divide-gray-200">
                  {aggregatedData.map((zone, index) => (
                    <tr key={index}>
                      <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">
                        {zone.zone}
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                        {zone.average.toFixed(2)} {currentSensorConfig?.unit}
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                        {zone.min.toFixed(2)} {currentSensorConfig?.unit}
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                        {zone.max.toFixed(2)} {currentSensorConfig?.unit}
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                        {zone.count}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default Analytics;