import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import { LandingPage } from './pages/LandingPage';
import { LoginPage } from './pages/LoginPage';
import { ManagerLoginPage } from './pages/ManagerLoginPage';
import { DriverLoginPage } from './pages/DriverLoginPage';
import { ManagerDashboard } from './pages/ManagerDashboard';
import { OrdersPage } from './pages/OrdersPage';
import { PharmaciesPage } from './pages/PharmaciesPage';
import { DriversPage } from './pages/DriversPage';
import { VehiclesPage } from './pages/VehiclesPage';
import { ScheduleGeneratorPage } from './pages/ScheduleGeneratorPage';
import { RoutesPage } from './pages/RoutesPage';
import { TimetablePage } from './pages/TimetablePage';
import { DeliveryMonitoringPage } from './pages/DeliveryMonitoringPage';
import { NotificationsPage } from './pages/NotificationsPage';
import { SettingsPage } from './pages/SettingsPage';
import { DriverDashboard } from './pages/DriverDashboard';
import { ComponentShowcase } from './pages/ComponentShowcase';
import './styles/global.css';

export function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          {/* Landing & Role Gateway */}
          <Route path="/" element={<LandingPage />} />

          {/* Role-Specific Logins */}
          <Route path="/login" element={<LoginPage />} />
          <Route path="/login/manager" element={<ManagerLoginPage />} />
          <Route path="/login/driver" element={<DriverLoginPage />} />

          {/* Engine 1 (WT) — Manager Command Centre Suite */}
          <Route path="/manager" element={<ManagerDashboard />} />
          <Route path="/manager/orders" element={<OrdersPage />} />
          <Route path="/manager/pharmacies" element={<PharmaciesPage />} />
          <Route path="/manager/drivers" element={<DriversPage />} />
          <Route path="/manager/vehicles" element={<VehiclesPage />} />
          <Route path="/manager/scheduler" element={<ScheduleGeneratorPage />} />
          <Route path="/manager/routes" element={<RoutesPage />} />
          <Route path="/manager/timetable" element={<TimetablePage />} />
          <Route path="/manager/monitoring" element={<DeliveryMonitoringPage />} />
          <Route path="/manager/notifications" element={<NotificationsPage />} />
          <Route path="/manager/settings" element={<SettingsPage />} />

          {/* Engine 1 (WT) — Driver Mobile Field App */}
          <Route path="/driver" element={<DriverDashboard />} />

          {/* Design System & Component Library Showcase */}
          <Route path="/components" element={<ComponentShowcase />} />
          <Route path="/showcase" element={<ComponentShowcase />} />

          {/* Catch-all Fallback */}
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}

export default App;
