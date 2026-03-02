import axios from 'axios';

const API_BASE_URL = '/api';

const client = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor to add auth token
client.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// Response interceptor to handle auth errors
client.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('token');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

// Auth API
export const authAPI = {
  login: async (username, password) => {
    const formData = new URLSearchParams();
    formData.append('username', username);
    formData.append('password', password);
    
    const response = await client.post('/auth/login', formData, {
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    });
    return response.data;
  },
  
  getCurrentUser: async () => {
    const response = await client.get('/auth/me');
    return response.data;
  },
  
  updateSettings: async (settings) => {
    const response = await client.put('/auth/me/settings', settings);
    return response.data;
  },
};

// Time Entries API
export const entriesAPI = {
  quickAdd: async (data) => {
    const response = await client.post('/entries/quick', data);
    return response.data;
  },
  
  create: async (data) => {
    const response = await client.post('/entries/', data);
    return response.data;
  },
  
  list: async (filters = {}) => {
    const params = new URLSearchParams();
    if (filters.month) params.append('month', filters.month);
    if (filters.uninvoicedOnly) params.append('uninvoiced_only', 'true');
    
    const response = await client.get(`/entries/?${params.toString()}`);
    return response.data;
  },
  
  getToday: async () => {
    const response = await client.get('/entries/today');
    return response.data;
  },
  
  getMonthSummary: async (month) => {
    const response = await client.get(`/entries/month/${month}`);
    return response.data;
  },
  
  get: async (id) => {
    const response = await client.get(`/entries/${id}`);
    return response.data;
  },
  
  update: async (id, data) => {
    const response = await client.put(`/entries/${id}`, data);
    return response.data;
  },
  
  delete: async (id) => {
    await client.delete(`/entries/${id}`);
  },
};

// Invoices API
export const invoicesAPI = {
  list: async (filters = {}) => {
    const params = new URLSearchParams();
    if (filters.status) params.append('status_filter', filters.status);
    
    const response = await client.get(`/invoices/?${params.toString()}`);
    return response.data;
  },
  
  get: async (id) => {
    const response = await client.get(`/invoices/${id}`);
    return response.data;
  },
  
  create: async (data) => {
    const response = await client.post('/invoices/', data);
    return response.data;
  },
  
  update: async (id, data) => {
    const response = await client.put(`/invoices/${id}`, data);
    return response.data;
  },
  
  delete: async (id) => {
    await client.delete(`/invoices/${id}`);
  },
  
  finalize: async (id) => {
    const response = await client.post(`/invoices/${id}/finalize`);
    return response.data;
  },
  
  downloadPdf: async (id) => {
    const response = await client.get(`/invoices/${id}/pdf`, {
      responseType: 'blob',
    });
    return response.data;
  },
};

export default client;
