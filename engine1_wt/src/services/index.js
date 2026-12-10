import apiClient from './apiClient';

function buildQuery(paramsObj = {}) {
  const params = new URLSearchParams();
  Object.entries(paramsObj).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== '') {
      params.set(key, value);
    }
  });
  const encoded = params.toString();
  return encoded ? `?${encoded}` : '';
}

export const authService = {
  async login({ email, password, role }) {
    const response = await apiClient.post('/auth/login', { email, password, role });
    if (response?.access_token) {
      apiClient.setToken(response.access_token);
      if (typeof window !== 'undefined' && response.user) {
        localStorage.setItem('mediroute_user', JSON.stringify(response.user));
      }
    }
    return response;
  },

  getProfile() {
    return apiClient.get('/auth/me');
  },

  async logout() {
    try {
      await apiClient.post('/auth/logout');
    } catch {
      // Clear local JWT even if the backend session already expired.
    } finally {
      apiClient.clearToken();
    }
  },
};

export const dashboardService = {
  getSummary: () => apiClient.get('/dashboard/summary'),
  getActivity: (limit = 10) => apiClient.get(`/dashboard/activity${buildQuery({ limit })}`),
  getMonitoring: () => apiClient.get('/dashboard/monitoring'),
};

export const ordersService = {
  listOrders: (filters = {}) =>
    apiClient.get(`/orders${buildQuery({ status: filters.status, pharmacy_id: filters.pharmacy_id })}`),
  getOrder: (id) => apiClient.get(`/orders/${id}`),
  createOrder: (orderData) => apiClient.post('/orders', orderData),
  updateOrder: (id, orderData) => apiClient.put(`/orders/${id}`, orderData),
  deleteOrder: (id) => apiClient.delete(`/orders/${id}`),
};

export const pharmaciesService = {
  listPharmacies: () => apiClient.get('/pharmacies'),
  createPharmacy: (data) => apiClient.post('/pharmacies', data),
  updatePharmacy: (id, data) => apiClient.put(`/pharmacies/${id}`, data),
};

export const driversService = {
  listDrivers: () => apiClient.get('/drivers'),
  createDriver: (data) => apiClient.post('/drivers', data),
  updateDriver: (id, data) => apiClient.put(`/drivers/${id}`, data),
};

export const vehiclesService = {
  listVehicles: () => apiClient.get('/vehicles'),
  createVehicle: (data) => apiClient.post('/vehicles', data),
  updateVehicle: (id, data) => apiClient.put(`/vehicles/${id}`, data),
};

export const schedulingService = {
  getOverview: () => apiClient.get('/schedule/overview'),
  generateSchedule: (params = { time_limit_seconds: 15, force_replan: false }) =>
    apiClient.post('/schedule/generate', params),
  validatePipeline: (params = { time_limit_seconds: 15 }) =>
    apiClient.post('/schedule/validate-pipeline', params),
  replanSchedule: (params = { time_limit_seconds: 15, trigger: 'MANUAL_REPLAN', reason: 'Manager replan' }) =>
    apiClient.post('/schedule/replan', params),
  getScheduleHistory: (limit = 50) => apiClient.get(`/schedule/history${buildQuery({ limit })}`),
  getScheduleHistoryDetail: (scheduleId) => apiClient.get(`/schedule/history/${scheduleId}`),
  getCurrentSchedule: () => apiClient.get('/schedule/current'),
  getTimetable: (dateStr = null, driverId = null) =>
    apiClient.get(`/timetable${buildQuery({ date: dateStr, driver_id: driverId })}`),
};

export const driverPortalService = {
  getMyProfile: () => apiClient.get('/driver/my-profile'),
  getMyRoute: () => apiClient.get('/driver/my-route'),
  getMyHistory: () => apiClient.get('/driver/my-history'),
  markStopDelivered(stopId, payload = {}) {
    const body =
      typeof payload === 'string'
        ? { recipient_name: 'Chief Receiving Pharmacist', delivery_notes: payload }
        : {
            recipient_name: payload.recipient_name || 'Chief Receiving Pharmacist',
            delivery_notes: payload.delivery_notes || 'Handover completed intact and temperature verified.',
            signature_proof: payload.signature_proof || null,
          };
    return apiClient.patch(`/driver/stops/${stopId}/deliver`, body);
  },
};

export const notificationsService = {
  listNotifications: (limit = 20) => apiClient.get(`/notifications${buildQuery({ limit })}`),
  markAsRead: (id) => apiClient.patch(`/notifications/${id}/read`),
  markAllAsRead: () => apiClient.patch('/notifications/mark-all-read'),
};

export const routingService = schedulingService;
export const trackingService = driverPortalService;

export default {
  auth: authService,
  dashboard: dashboardService,
  orders: ordersService,
  pharmacies: pharmaciesService,
  drivers: driversService,
  vehicles: vehiclesService,
  scheduling: schedulingService,
  driver: driverPortalService,
  notifications: notificationsService,
};
