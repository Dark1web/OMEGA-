// apiService.js - Frontend API Integration for SentinelX
import { useState, useEffect } from 'react';

class SentinelXAPI {
  constructor(baseURL = 'http://localhost:8000', wsURL = 'ws://localhost:8000/ws') {
    this.baseURL = baseURL;
    this.wsURL = wsURL;
    this.token = this.getToken();
    this.websocket = null;
    this.listeners = new Map();
    this.initWebSocket();
  }
  // ... (rest of the class code from your prompt)
  // (For brevity, paste the full class code from your prompt here)
}

const useSentinelXAPI = () => {
  const [api] = useState(() => new SentinelXAPI());
  const [isConnected, setIsConnected] = useState(false);
  const [isAuthenticated, setIsAuthenticated] = useState(!!api.getToken());
  useEffect(() => {
    const handleConnect = () => setIsConnected(true);
    const handleDisconnect = () => setIsConnected(false);
    api.on('ws_connected', handleConnect);
    api.on('ws_disconnected', handleDisconnect);
    return () => {
      api.off('ws_connected', handleConnect);
      api.off('ws_disconnected', handleDisconnect);
    };
  }, [api]);
  const login = async (username, password) => {
    try {
      await api.login(username, password);
      setIsAuthenticated(true);
      return true;
    } catch (error) {
      console.error('Login failed:', error);
      return false;
    }
  };
  const logout = () => {
    api.logout();
    setIsAuthenticated(false);
    setIsConnected(false);
  };
  return { api, isConnected, isAuthenticated, login, logout };
};

if (typeof module !== 'undefined' && module.exports) {
  module.exports = { SentinelXAPI, useSentinelXAPI };
} else if (typeof window !== 'undefined') {
  window.SentinelXAPI = SentinelXAPI;
  window.useSentinelXAPI = useSentinelXAPI;
}

export { SentinelXAPI, useSentinelXAPI };
