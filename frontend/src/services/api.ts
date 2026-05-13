import axios from 'axios';
import { User, Token, SearchResponse, SearchHistoryItem, SearchRequest, UserCreate, UserLogin, EmailRequest } from '../types';

const API_BASE_URL = 'http://localhost:8000';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor to add auth token
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }

    const requestUrl = `${config.baseURL ?? ''}${config.url ?? ''}`;
    console.log(`[API DEBUG] ${config.method?.toUpperCase()} ${requestUrl}`);

    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// Response interceptor to handle auth errors
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      // Clear auth data without hard redirect to prevent infinite loops
      localStorage.removeItem('token');
      localStorage.removeItem('user');
      // Let React handle the redirect through auth state changes, not hard redirect
      localStorage.setItem('auth-cleared', 'true');
    }
    return Promise.reject(error);
  }
);

// Auth endpoints
export const authAPI = {
  register: async (userData: UserCreate): Promise<Token> => {
    const response = await api.post('/api/auth/register', userData);
    return response.data;
  },

  login: async (userData: UserLogin): Promise<Token> => {
    const response = await api.post('/api/auth/login', userData);
    return {
      ...response.data,
      token: response.data.token ?? response.data.access_token,
    };
  },

  getCurrentUser: async (): Promise<User> => {
    const response = await api.get('/api/auth/me');
    return response.data;
  },
};

// Search endpoints
export const searchAPI = {
  performSearch: async (searchData: SearchRequest): Promise<SearchResponse> => {
    const response = await api.post('/api/search', searchData);
    return response.data;
  },

  getHistory: async (limit: number = 20): Promise<SearchHistoryItem[]> => {
    const response = await api.get(`/api/search/history?limit=${limit}`);
    return response.data;
  },

  getResult: async (searchId: number): Promise<SearchResponse> => {
    const response = await api.get(`/api/search/${searchId}`);
    return response.data;
  },
};

// Export endpoints
export const exportAPI = {
  downloadPDF: async (searchId: number): Promise<Blob> => {
    const response = await api.get(`/export/pdf/${searchId}`, {
      responseType: 'blob',
    });
    return response.data;
  },

  sendEmail: async (emailData: EmailRequest): Promise<{ message: string }> => {
    const response = await api.post('/export/email', emailData);
    return response.data;
  },
};

export default api;