import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { authService, notificationsService } from '../services';

const AuthContext = createContext(null);

const DEFAULT_MANAGER_USER = {
  id: 'USR-MGR-01',
  name: 'Logistics Director',
  email: 'manager@mediroute.io',
  role: 'MANAGER',
  warehouse: 'Hubballi Central Warehouse (APMC Amargol)',
};

const DRIVER_FALLBACK_EMAILS = {
  'DRV-01': 'rajesh@mediroute.io',
  'DRV-02': 'anand@mediroute.io',
  'DRV-03': 'suresh@mediroute.io',
};

function loadStoredSessionUser() {
  try {
    const raw = localStorage.getItem('mediroute_user');
    return raw ? JSON.parse(raw) : DEFAULT_MANAGER_USER;
  } catch {
    return DEFAULT_MANAGER_USER;
  }
}

function mapApiNotification(record) {
  return {
    id: record.notification_id,
    title: record.title,
    message: record.message,
    time: new Date(record.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
    type: record.notification_type?.toLowerCase() || 'info',
    read: Boolean(record.is_read),
    relatedRouteId: record.related_route_id,
    relatedOrderId: record.related_order_id,
  };
}

function buildWsNotificationUrl() {
  if (import.meta.env.VITE_WS_URL) {
    return import.meta.env.VITE_WS_URL;
  }
  const apiUrl = import.meta.env.VITE_API_BASE_URL || '';
  if (apiUrl.startsWith('http://') || apiUrl.startsWith('https://')) {
    const parsed = new URL(apiUrl);
    const wsProto = parsed.protocol === 'https:' ? 'wss:' : 'ws:';
    return `${wsProto}//${parsed.host}/ws/notifications`;
  }
  const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
  return `${protocol}//${window.location.host}/ws/notifications`;
}

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(loadStoredSessionUser);
  const [notifications, setNotifications] = useState([]);
  const [loading, setLoading] = useState(false);

  const fetchLiveNotifications = useCallback(async () => {
    // Skip unauthenticated polling to avoid spurious 401 noise before sign-in.
    if (!localStorage.getItem('mediroute_token')) return;

    try {
      const resp = await notificationsService.listNotifications(20);
      if (resp?.notifications) {
        setNotifications(resp.notifications.map(mapApiNotification));
      }
    } catch {
      // Preserve last fetched alerts if the backend restarts mid-session.
    }
  }, []);

  useEffect(() => {
    fetchLiveNotifications();

    let ws = null;
    let reconnectTimer = null;

    const connectWebSocket = () => {
      try {
        ws = new WebSocket(buildWsNotificationUrl());

        ws.onmessage = (event) => {
          try {
            const payload = JSON.parse(event.data);
            if (payload.type !== 'DELIVERY_COMPLETED' && payload.type !== 'NOTIFICATION') {
              return;
            }
            const alert = {
              id: `ws-${Date.now()}`,
              title: payload.title || 'Logistics Update',
              message: payload.message || '',
              time: 'Just now',
              type: 'success',
              read: false,
              relatedRouteId: payload.route_id,
              relatedOrderId: payload.order_id,
            };
            setNotifications((prev) => [alert, ...prev]);
            window.dispatchEvent(new CustomEvent('mediroute:event', { detail: payload }));
          } catch {
            // Ignore malformed socket frames.
          }
        };

        ws.onclose = () => {
          reconnectTimer = setTimeout(connectWebSocket, 5000);
        };
      } catch {
        // Polling fallback remains active below.
      }
    };

    connectWebSocket();
    const pollTimer = setInterval(fetchLiveNotifications, 10000);

    return () => {
      clearInterval(pollTimer);
      if (reconnectTimer) clearTimeout(reconnectTimer);
      if (ws) {
        ws.onclose = null;
        ws.close();
      }
    };
  }, [fetchLiveNotifications]);

  const loginWithCredentials = async ({ email, password, role }) => {
    setLoading(true);
    try {
      const resp = await authService.login({ email, password, role });
      const userData = {
        id: resp.user.user_id,
        name: resp.user.name,
        email: resp.user.email,
        role: resp.user.role,
        warehouse: 'Hubballi Central Warehouse (APMC Amargol)',
      };
      setUser(userData);
      localStorage.setItem('mediroute_user', JSON.stringify(userData));
      await fetchLiveNotifications();
      return { success: true, user: userData };
    } finally {
      setLoading(false);
    }
  };

  const loginAs = async (role, driverData = {}) => {
    const email =
      role === 'MANAGER'
        ? DEFAULT_MANAGER_USER.email
        : driverData.email || DRIVER_FALLBACK_EMAILS[driverData.id] || 'rajesh@mediroute.io';

    try {
      return await loginWithCredentials({ email, password: 'MediRoute2026!', role });
    } catch {
      const fallbackUser =
        role === 'MANAGER'
          ? DEFAULT_MANAGER_USER
          : {
              id: driverData.id || 'USR-DRV-01',
              name: driverData.name || 'Rajesh Kumar',
              email,
              role: 'DRIVER',
              vehicle: driverData.vehicle || 'Cargo Auto (KA-25-EA-1001)',
              warehouse: 'Hubballi Central Warehouse',
            };
      setUser(fallbackUser);
      return { success: true, user: fallbackUser };
    }
  };

  const logout = async () => {
    try {
      await authService.logout();
    } catch {
      // Ignore network errors during sign-out cleanup.
    }
    setUser(null);
    localStorage.removeItem('mediroute_user');
  };

  const markAllNotificationsRead = async () => {
    setNotifications((prev) => prev.map((n) => ({ ...n, read: true })));
    try {
      await notificationsService.markAllAsRead();
    } catch {
      // Best-effort sync with DBMS notification table.
    }
  };

  const addNotification = (notif) => {
    setNotifications((prev) => [
      { id: `nt-${Date.now()}`, time: 'Just now', read: false, ...notif },
      ...prev,
    ]);
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        isAuthenticated: !!user,
        loading,
        loginWithCredentials,
        loginAs,
        logout,
        notifications,
        unreadCount: notifications.filter((n) => !n.read).length,
        markAllNotificationsRead,
        addNotification,
        refreshNotifications: fetchLiveNotifications,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};

export default AuthContext;
