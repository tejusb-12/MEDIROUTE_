/**
 * Unified HTTP API Client connecting Engine 1 (WT) to the FastAPI gateway.
 */

function resolveDefaultBaseUrl() {
  if (import.meta.env.VITE_API_BASE_URL) {
    return import.meta.env.VITE_API_BASE_URL;
  }
  // When running Vite dev server directly, proxy /api to FastAPI on port 8000.
  if (typeof window !== 'undefined' && window.location.origin.includes('5173')) {
    return '/api';
  }
  return 'http://127.0.0.1:8000/api';
}

async function parseErrorResponse(response) {
  let payload = {};
  try {
    payload = await response.json();
  } catch {
    payload = { message: response.statusText };
  }
  const err = new Error(payload.detail || payload.message || `HTTP ${response.status}`);
  err.status = response.status;
  err.data = payload;
  return err;
}

class ApiClient {
  constructor(baseUrl = resolveDefaultBaseUrl()) {
    this.baseUrl = baseUrl;
    this.authToken = typeof window !== 'undefined' ? localStorage.getItem('mediroute_token') : null;
  }

  setToken(token) {
    this.authToken = token;
    if (typeof window === 'undefined') return;

    if (token) {
      localStorage.setItem('mediroute_token', token);
    } else {
      localStorage.removeItem('mediroute_token');
    }
  }

  clearToken() {
    this.authToken = null;
    if (typeof window === 'undefined') return;
    localStorage.removeItem('mediroute_token');
    localStorage.removeItem('mediroute_user');
  }

  async request(endpoint, options = {}) {
    const cleanEndpoint = endpoint.startsWith('/') ? endpoint : `/${endpoint}`;
    const headers = {
      'Content-Type': 'application/json',
      Accept: 'application/json',
      ...options.headers,
    };

    if (this.authToken) {
      headers.Authorization = `Bearer ${this.authToken}`;
    }

    const fetchOptions = { ...options, headers };
    if (options.body && typeof options.body === 'object') {
      fetchOptions.body = JSON.stringify(options.body);
    }

    try {
      const response = await fetch(`${this.baseUrl}${cleanEndpoint}`, fetchOptions);
      if (!response.ok) {
        throw await parseErrorResponse(response);
      }
      return response.status === 204 ? null : await response.json();
    } catch (err) {
      console.warn(`[MediRoute API] ${options.method || 'GET'} ${cleanEndpoint} failed:`, err.message);
      throw err;
    }
  }

  get(endpoint, headers = {}) {
    return this.request(endpoint, { method: 'GET', headers });
  }

  post(endpoint, body, headers = {}) {
    return this.request(endpoint, { method: 'POST', body, headers });
  }

  put(endpoint, body, headers = {}) {
    return this.request(endpoint, { method: 'PUT', body, headers });
  }

  patch(endpoint, body, headers = {}) {
    return this.request(endpoint, { method: 'PATCH', body, headers });
  }

  delete(endpoint, headers = {}) {
    return this.request(endpoint, { method: 'DELETE', headers });
  }
}

export const apiClient = new ApiClient();
export default apiClient;
