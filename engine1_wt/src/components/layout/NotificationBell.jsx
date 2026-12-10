import React, { useState, useRef, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Bell, CheckCheck, Clock, CheckCircle2, AlertCircle } from 'lucide-react';
import { IconButton } from '../common/SecondaryButton';
import './layout.css';

export const NotificationBell = ({
  notifications = [],
  unreadCount = 0,
  onMarkAllRead,
  onNotificationClick,
}) => {
  const [isOpen, setIsOpen] = useState(false);
  const containerRef = useRef(null);

  useEffect(() => {
    const handleOutsideClick = (e) => {
      if (containerRef.current && !containerRef.current.contains(e.target)) {
        setIsOpen(false);
      }
    };
    document.addEventListener('mousedown', handleOutsideClick);
    return () => document.removeEventListener('mousedown', handleOutsideClick);
  }, []);

  return (
    <div className="mr-notification-bell-wrap" ref={containerRef}>
      <div className="mr-bell-button-wrap">
        <IconButton
          icon={Bell}
          label="Notifications"
          onClick={() => setIsOpen(!isOpen)}
          active={isOpen}
          variant="ghost"
        />
        {unreadCount > 0 && (
          <span className="mr-bell-badge animate-pulse-glow">
            {unreadCount > 9 ? '9+' : unreadCount}
          </span>
        )}
      </div>

      <AnimatePresence>
        {isOpen && (
          <motion.div
            initial={{ opacity: 0, y: 10, scale: 0.96 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: 6, scale: 0.96 }}
            transition={{ duration: 0.18 }}
            className="mr-notifications-popover"
          >
            <div className="mr-notifications-header">
              <div className="mr-notifications-title-row">
                <h4 className="mr-notifications-title">Logistics Feed</h4>
                {unreadCount > 0 && (
                  <span className="mr-notifications-count">{unreadCount} new</span>
                )}
              </div>
              {onMarkAllRead && (
                <button className="mr-notifications-mark-read" onClick={onMarkAllRead}>
                  <CheckCheck size={14} />
                  <span>Mark all read</span>
                </button>
              )}
            </div>

            <div className="mr-notifications-list">
              {notifications.length === 0 ? (
                <div className="mr-notifications-empty">
                  <p>All delivery routes operational. No pending alerts.</p>
                </div>
              ) : (
                notifications.map((item) => (
                  <div
                    key={item.id}
                    onClick={() => {
                      if (onNotificationClick) onNotificationClick(item);
                      setIsOpen(false);
                    }}
                    className={`mr-notification-item ${!item.read ? 'unread' : ''}`}
                  >
                    <div className={`mr-notification-icon-wrap icon-${item.type || 'info'}`}>
                      {item.type === 'success' ? (
                        <CheckCircle2 size={16} />
                      ) : (
                        <AlertCircle size={16} />
                      )}
                    </div>
                    <div className="mr-notification-content">
                      <div className="mr-notification-header-row">
                        <span className="mr-notification-label">{item.title}</span>
                        <span className="mr-notification-time">
                          <Clock size={11} /> {item.time}
                        </span>
                      </div>
                      <p className="mr-notification-message">{item.message}</p>
                    </div>
                  </div>
                ))
              )}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
};

export const ProfileMenu = ({
  user = { name: 'Tejus B (Logistics Lead)', role: 'MANAGER', email: 'manager@mediroute.in' },
  onLogout,
  onSwitchRole,
}) => {
  const [isOpen, setIsOpen] = useState(false);
  const menuRef = useRef(null);

  useEffect(() => {
    const handleOutsideClick = (e) => {
      if (menuRef.current && !menuRef.current.contains(e.target)) {
        setIsOpen(false);
      }
    };
    document.addEventListener('mousedown', handleOutsideClick);
    return () => document.removeEventListener('mousedown', handleOutsideClick);
  }, []);

  const initials = user.name
    .split(' ')
    .map((n) => n[0])
    .join('')
    .substring(0, 2)
    .toUpperCase();

  return (
    <div className="mr-profile-menu-wrap" ref={menuRef}>
      <button
        type="button"
        className="mr-profile-trigger"
        onClick={() => setIsOpen(!isOpen)}
        aria-label="User profile"
      >
        <div className="mr-avatar">
          <span>{initials}</span>
          <span className="mr-avatar-status-dot" />
        </div>
        <div className="mr-profile-text">
          <span className="mr-profile-name">{user.name}</span>
          <span className="mr-profile-role">{user.role}</span>
        </div>
      </button>

      <AnimatePresence>
        {isOpen && (
          <motion.div
            initial={{ opacity: 0, y: 10, scale: 0.96 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: 6, scale: 0.96 }}
            transition={{ duration: 0.18 }}
            className="mr-profile-dropdown"
          >
            <div className="mr-dropdown-user-info">
              <p className="mr-dropdown-name">{user.name}</p>
              <p className="mr-dropdown-email">{user.email || 'operator@mediroute.in'}</p>
              <div className="mr-dropdown-role-tag">
                <span>{user.role}</span>
                <span className="mr-hub-tag">Hubballi HQ</span>
              </div>
            </div>

            <div className="mr-dropdown-divider" />

            <div className="mr-dropdown-actions">
              {onSwitchRole && (
                <button
                  className="mr-dropdown-item"
                  onClick={() => {
                    setIsOpen(false);
                    onSwitchRole();
                  }}
                >
                  Switch to {user.role === 'MANAGER' ? 'Driver View' : 'Manager View'}
                </button>
              )}
              {onLogout && (
                <button
                  className="mr-dropdown-item item-danger"
                  onClick={() => {
                    setIsOpen(false);
                    onLogout();
                  }}
                >
                  Sign Out
                </button>
              )}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
};

