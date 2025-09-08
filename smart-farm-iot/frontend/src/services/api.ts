import axios from 'axios';

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 10000,
});

// Request interceptor
api.interceptors.request.use(
  (config) => {
    // Add auth token if available
    const token = localStorage.getItem('auth_token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// Response interceptor
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      // Handle unauthorized access
      localStorage.removeItem('auth_token');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

// Types
export interface SensorData {
  id: number;
  zone_id: string;
  sensor_type: string;
  value: number;
  unit: string;
  timestamp: string;
  device_id?: string;
}

export interface Alert {
  id: number;
  zone_id: string;
  sensor_type?: string;
  alert_type: string;
  message: string;
  severity: 'info' | 'warning' | 'critical';
  is_active: boolean;
  created_at: string;
  acknowledged_at?: string;
  resolved_at?: string;
}

export interface Zone {
  id: string;
  name: string;
  description?: string;
  crop_type?: string;
}

export interface LLMInsightRequest {
  query: string;
  zone_id?: string;
  include_recommendations?: boolean;
}

export interface LLMInsightResponse {
  insights: string;
  timestamp: string;
  confidence?: number;
}

// API functions
export const apiService = {
  // Sensor Data
  async getSensorData(params?: {
    zone_id?: string;
    sensor_type?: string;
    hours?: number;
  }): Promise<SensorData[]> {
    const response = await api.get('/api/sensor-data', { params });
    return response.data;
  },

  async createSensorData(data: Omit<SensorData, 'id' | 'timestamp'>): Promise<SensorData> {
    const response = await api.post('/api/sensor-data', data);
    return response.data;
  },

  async getLatestSensorData(): Promise<Record<string, Record<string, SensorData>>> {
    const response = await api.get('/api/sensor-data/latest');
    return response.data;
  },

  // Alerts
  async getAlerts(activeOnly: boolean = true): Promise<Alert[]> {
    const response = await api.get('/api/alerts', { 
      params: { active_only: activeOnly } 
    });
    return response.data;
  },

  async acknowledgeAlert(alertId: number): Promise<void> {
    await api.put(`/api/alerts/${alertId}/acknowledge`);
  },

  // Zones
  async getZones(): Promise<Zone[]> {
    const response = await api.get('/api/zones');
    return response.data;
  },

  async createZone(zone: Omit<Zone, 'id'>): Promise<Zone> {
    const response = await api.post('/api/zones', zone);
    return response.data;
  },

  // LLM Integration
  async getLLMInsights(request: LLMInsightRequest): Promise<LLMInsightResponse> {
    const response = await api.post('/api/llm/insights', request);
    return response.data;
  },

  async chatWithLLM(message: string): Promise<{ response: string; timestamp: string }> {
    const response = await api.post('/api/llm/chat', { message });
    return response.data;
  },

  // Analytics
  async getAnalytics(params: {
    zone_id?: string;
    sensor_type?: string;
    start_date: string;
    end_date: string;
    aggregation?: 'hourly' | 'daily' | 'weekly';
  }): Promise<any> {
    const response = await api.get('/api/analytics', { params });
    return response.data;
  },

  // Health check
  async healthCheck(): Promise<{ status: string; timestamp: string }> {
    const response = await api.get('/health');
    return response.data;
  },
};

export { api };
export default apiService;