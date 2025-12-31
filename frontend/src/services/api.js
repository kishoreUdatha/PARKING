import axios from 'axios';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:5000';

const api = axios.create({
  baseURL: `${API_URL}/api`,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Parking API
export const parkingAPI = {
  getAllSlots: () => api.get('/parking/slots'),
  getSlotById: (slotId) => api.get(`/parking/slots/${slotId}`),
  getCurrentlyParked: () => api.get('/parking/vehicles'),
  searchVehicle: (plateNumber) => api.get(`/parking/search/${plateNumber}`),
  registerEntry: (data) => api.post('/parking/entry', data),
  processExit: (data) => api.post('/parking/exit', data),
};

// Reservation API
export const reservationAPI = {
  create: (data) => api.post('/reservations', data),
  getActive: () => api.get('/reservations/active'),
  getUserReservations: (phone) => api.get(`/reservations/user/${phone}`),
  getById: (id) => api.get(`/reservations/${id}`),
  cancel: (id, reason) => api.put(`/reservations/${id}/cancel`, { reason }),
};

// Payment API
export const paymentAPI = {
  createOrder: (transactionId, amount) =>
    api.post('/payments/create-order', { transactionId, amount }),
  verifyPayment: (data) => api.post('/payments/verify', data),
  markManualPayment: (transactionId, paymentMethod) =>
    api.post('/payments/manual', { transactionId, paymentMethod }),
  getTransaction: (id) => api.get(`/payments/transaction/${id}`),
  getAllTransactions: (params) => api.get('/payments/transactions', { params }),
  getRevenueStats: (params) => api.get('/payments/revenue/stats', { params }),
};

// Dashboard API
export const dashboardAPI = {
  getStats: () => api.get('/dashboard/stats'),
};

export default api;
