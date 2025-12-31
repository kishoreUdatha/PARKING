import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:5000/api';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json'
  }
});

// Vehicles API
export const vehiclesAPI = {
  getAll: (status = 'active') => api.get(`/vehicles?status=${status}`),
  getById: (id) => api.get(`/vehicles/${id}`),
  getByPlate: (licensePlate) => api.get(`/vehicles/plate/${licensePlate}`),
  entry: (data) => api.post('/entry', data),
  exit: (data) => api.post('/exit', data)
};

// Slots API
export const slotsAPI = {
  getAll: (params = {}) => api.get('/slots', { params }),
  getById: (id) => api.get(`/slots/${id}`),
  getAvailable: (params = {}) => api.get('/slots/available', { params }),
  getSummary: () => api.get('/slots/summary'),
  updateStatus: (id, data) => api.put(`/slots/${id}/update`, data)
};

// Reservations API
export const reservationsAPI = {
  create: (data) => api.post('/reservations', data),
  getAll: (params = {}) => api.get('/reservations', { params }),
  getById: (id) => api.get(`/reservations/${id}`),
  cancel: (id) => api.post(`/reservations/${id}/cancel`),
  fulfill: (id) => api.post(`/reservations/${id}/fulfill`),
  cleanupExpired: () => api.post('/reservations/cleanup-expired')
};

// Billing API
export const billingAPI = {
  getPricing: () => api.get('/billing/pricing'),
  calculate: (data) => api.post('/billing/calculate', data),
  getTransactions: (params = {}) => api.get('/billing/transactions', { params }),
  getTransaction: (id) => api.get(`/billing/transactions/${id}`),
  getReceipt: (id) => api.get(`/billing/transactions/${id}/receipt`, { responseType: 'blob' }),
  getRevenue: (period = 'today') => api.get(`/billing/revenue?period=${period}`),
  updatePayment: (id, data) => api.put(`/billing/transactions/${id}/update-payment`, data)
};

// Admin API
export const adminAPI = {
  getDashboard: () => api.get('/admin/dashboard'),
  getCameraStatus: () => api.get('/admin/camera-status'),
  health: () => api.get('/admin/health'),
  initSlots: () => api.post('/admin/init-slots'),
  resetDatabase: (confirm) => api.post('/admin/reset-database', { confirm })
};

export default api;
