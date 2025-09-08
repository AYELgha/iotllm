import { useEffect, useState, useCallback } from 'react';
import { toast } from 'react-hot-toast';

interface WebSocketMessage {
  type: string;
  data: any;
  timestamp?: string;
}

interface UseWebSocketReturn {
  isConnected: boolean;
  lastMessage: WebSocketMessage | null;
  sendMessage: (message: any) => void;
  connect: () => void;
  disconnect: () => void;
}

export const useWebSocket = (url?: string): UseWebSocketReturn => {
  const [socket, setSocket] = useState<WebSocket | null>(null);
  const [isConnected, setIsConnected] = useState(false);
  const [lastMessage, setLastMessage] = useState<WebSocketMessage | null>(null);

  const wsUrl = url || `${window.location.protocol === 'https:' ? 'wss:' : 'ws:'}//${window.location.host}/ws`;

  const connect = useCallback(() => {
    if (socket?.readyState === WebSocket.OPEN) {
      return;
    }

    try {
      const ws = new WebSocket(wsUrl);

      ws.onopen = () => {
        console.log('WebSocket connected');
        setIsConnected(true);
        toast.success('Connected to real-time updates');
      };

      ws.onmessage = (event) => {
        try {
          const message: WebSocketMessage = JSON.parse(event.data);
          setLastMessage(message);
          
          // Handle different message types
          handleMessage(message);
        } catch (error) {
          console.error('Failed to parse WebSocket message:', error);
        }
      };

      ws.onclose = (event) => {
        console.log('WebSocket disconnected:', event.code, event.reason);
        setIsConnected(false);
        setSocket(null);
        
        if (!event.wasClean) {
          toast.error('Connection lost. Attempting to reconnect...');
          // Attempt to reconnect after a delay
          setTimeout(() => {
            connect();
          }, 3000);
        }
      };

      ws.onerror = (error) => {
        console.error('WebSocket error:', error);
        toast.error('WebSocket connection error');
      };

      setSocket(ws);
    } catch (error) {
      console.error('Failed to create WebSocket connection:', error);
      toast.error('Failed to establish real-time connection');
    }
  }, [wsUrl]);

  const disconnect = useCallback(() => {
    if (socket) {
      socket.close(1000, 'User initiated disconnect');
      setSocket(null);
      setIsConnected(false);
    }
  }, [socket]);

  const sendMessage = useCallback((message: any) => {
    if (socket?.readyState === WebSocket.OPEN) {
      socket.send(JSON.stringify(message));
    } else {
      console.warn('WebSocket is not connected');
      toast.error('Cannot send message: not connected');
    }
  }, [socket]);

  const handleMessage = (message: WebSocketMessage) => {
    switch (message.type) {
      case 'sensor_data':
        // Handle sensor data updates
        console.log('New sensor data:', message.data);
        break;
      
      case 'alert':
        // Handle new alerts
        const alert = message.data;
        const alertMessage = `${alert.severity.toUpperCase()}: ${alert.message}`;
        
        if (alert.severity === 'critical') {
          toast.error(alertMessage, { duration: 8000 });
        } else if (alert.severity === 'warning') {
          toast(alertMessage, { 
            icon: '⚠️',
            duration: 6000,
            style: { background: '#f59e0b', color: 'white' }
          });
        } else {
          toast(alertMessage, { 
            icon: 'ℹ️',
            duration: 4000,
            style: { background: '#3b82f6', color: 'white' }
          });
        }
        break;
      
      case 'device_status_update':
        // Handle device status updates
        console.log('Device status update:', message.data);
        break;
      
      case 'system_message':
        // Handle system messages
        toast(message.data.message, {
          icon: message.data.type === 'error' ? '❌' : 'ℹ️',
          duration: 5000
        });
        break;
      
      default:
        console.log('Unknown message type:', message.type, message.data);
    }
  };

  // Auto-connect on mount
  useEffect(() => {
    connect();
    
    return () => {
      disconnect();
    };
  }, [connect, disconnect]);

  // Ping/pong to keep connection alive
  useEffect(() => {
    if (!isConnected) return;

    const pingInterval = setInterval(() => {
      if (socket?.readyState === WebSocket.OPEN) {
        sendMessage({ type: 'ping', timestamp: new Date().toISOString() });
      }
    }, 30000); // Ping every 30 seconds

    return () => clearInterval(pingInterval);
  }, [isConnected, socket, sendMessage]);

  return {
    isConnected,
    lastMessage,
    sendMessage,
    connect,
    disconnect,
  };
};