import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Sidebar } from './Sidebar';
import { TopNavigation } from './TopNavigation';
import { ToastContainer } from '../common/ToastNotification';
import { useAuth } from '../../context/AuthContext';

/**
 * Shared frame for all Manager Command Centre pages so each page only manages
 * its own domain view instead of repeating Sidebar, TopNavigation, and logout handlers.
 */
export const ManagerShell = ({
  children,
  toasts = [],
  onDismissToast,
  onOpenNewOrder,
  onTriggerReplan,
}) => {
  const navigate = useNavigate();
  const { user, logout, notifications, unreadCount } = useAuth();
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  return (
    <div className="mr-dashboard-layout theme-manager">
      <Sidebar
        collapsed={sidebarCollapsed}
        onToggleCollapse={() => setSidebarCollapsed((prev) => !prev)}
      />

      <div className="mr-dashboard-main">
        <TopNavigation
          user={user}
          notifications={notifications}
          unreadCount={unreadCount}
          onLogout={handleLogout}
          onSwitchRole={() => navigate('/driver')}
          onOpenNewOrder={onOpenNewOrder}
          onTriggerReplan={onTriggerReplan}
        />

        <main className="mr-dashboard-content">{children}</main>
      </div>

      {toasts.length > 0 && <ToastContainer toasts={toasts} onDismiss={onDismissToast} />}
    </div>
  );
};

export default ManagerShell;
