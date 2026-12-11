import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  Bell,
  CheckCircle2,
  Clock,
  AlertTriangle,
  Info,
  CheckCheck,
  Trash2,
  Filter,
  RefreshCw,
  Truck,
  Package,
  CalendarCheck,
  AlertCircle,
  ShieldAlert,
} from 'lucide-react';
import { ManagerShell } from '../components/layout/ManagerShell';
import { PageHeader, SectionHeader } from '../components/layout/PageHeader';
import { StatusBadge } from '../components/common/StatusBadge';
import { PrimaryButton, SecondaryButton } from '../components/common/PrimaryButton';
import { useAuth } from '../context/AuthContext';
import { filterNotificationsByCategory } from '../utils/logisticsFormatters';
import { notificationsService } from '../services';

function getNotificationIcon(item) {
  const title = (item.title || '').toLowerCase();
  if (title.includes('delivery') || item.type === 'success') {
    return <CheckCircle2 size={18} className="text-success" />;
  }
  if (title.includes('failed') || item.type === 'error') {
    return <AlertCircle size={18} className="text-warning" />;
  }
  if (title.includes('unavailable') || title.includes('conflict') || item.type === 'warning') {
    return <AlertTriangle size={18} style={{ color: '#F5AD42' }} />;
  }
  if (title.includes('schedule') || title.includes('route')) {
    return <Truck size={18} className="text-cyan" />;
  }
  return <Info size={18} className="text-cyan" />;
}

export const NotificationsPage = () => {
  const navigate = useNavigate();
  const { notifications, unreadCount, markAllNotificationsRead, refreshNotifications } = useAuth();

  const [filterCategory, setFilterCategory] = useState('ALL');
  const [markingId, setMarkingId] = useState(null);

  const handleMarkSingleRead = async (id) => {
    setMarkingId(id);
    try {
      await notificationsService.markAsRead(id);
      if (refreshNotifications) {
        await refreshNotifications();
      }
    } catch {
      // Ignore transient network errors when acknowledging alerts.
    } finally {
      setMarkingId(null);
    }
  };

  const filteredNotifs = filterNotificationsByCategory(notifications, filterCategory);

  return (
    <ManagerShell
      onTriggerReplan={() => navigate('/manager/scheduler')}
      onOpenNewOrder={() => navigate('/manager/orders')}
    >
          <PageHeader
            title="Logistics Notification Centre"
            subtitle="Real-time operational event bus receiving courier delivery receipts, schedule dispatches, and fleet status alerts."
            badge={<StatusBadge status={unreadCount > 0 ? "warning" : "success"} label={`${unreadCount} Unread Alerts`} pulse={unreadCount > 0} />}
            breadcrumbs={[
              { label: 'Command Centre', href: '/manager' },
              { label: 'Notifications' },
            ]}
            actions={
              <div className="flex gap-2">
                <SecondaryButton
                  size="md"
                  variant="outline"
                  icon={RefreshCw}
                  onClick={refreshNotifications}
                >
                  Sync Bus
                </SecondaryButton>
                <PrimaryButton
                  size="md"
                  variant="cyan"
                  icon={CheckCheck}
                  onClick={markAllNotificationsRead}
                  disabled={unreadCount === 0}
                >
                  Mark All Read
                </PrimaryButton>
              </div>
            }
          />

          <div className="telemetry-card mb-6" style={{ padding: 'var(--mr-space-5)' }}>
            {/* FILTER CATEGORY PILLS (Section 5) */}
            <div className="flex items-center justify-between mb-4 pb-3" style={{ borderBottom: '1px solid var(--border-color)' }}>
              <div className="flex items-center gap-2 flex-wrap">
                <button
                  type="button"
                  className={`mr-city-zone-pill ${filterCategory === 'ALL' ? 'zone-hubballi' : ''}`}
                  onClick={() => setFilterCategory('ALL')}
                >
                  All Notifications ({notifications.length})
                </button>
                <button
                  type="button"
                  className={`mr-city-zone-pill ${filterCategory === 'UNREAD' ? 'zone-hubballi' : ''}`}
                  onClick={() => setFilterCategory('UNREAD')}
                >
                  Unread ({unreadCount})
                </button>
                <button
                  type="button"
                  className={`mr-city-zone-pill ${filterCategory === 'DELIVERIES' ? 'zone-dharwad' : ''}`}
                  onClick={() => setFilterCategory('DELIVERIES')}
                >
                  Delivery Confirmations
                </button>
                <button
                  type="button"
                  className={`mr-city-zone-pill ${filterCategory === 'SCHEDULES' ? 'zone-hubballi' : ''}`}
                  onClick={() => setFilterCategory('SCHEDULES')}
                >
                  Schedules & Routes
                </button>
                <button
                  type="button"
                  className={`mr-city-zone-pill ${filterCategory === 'ALERTS' ? 'zone-hubballi' : ''}`}
                  onClick={() => setFilterCategory('ALERTS')}
                >
                  Alerts & Warnings
                </button>
              </div>
            </div>

            {/* NOTIFICATIONS LIST (Section 5) */}
            <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--mr-space-3)' }}>
              {filteredNotifs.length === 0 ? (
                <div style={{ padding: '48px', textAlign: 'center', color: 'var(--text-muted)' }}>
                  <Bell size={36} style={{ margin: '0 auto 12px', opacity: 0.3 }} />
                  <p>No notifications match the selected category filter.</p>
                </div>
              ) : (
                filteredNotifs.map((item) => (
                  <motion.div
                    key={item.id}
                    layout
                    style={{
                      display: 'flex',
                      alignItems: 'flex-start',
                      justifyContent: 'space-between',
                      gap: '14px',
                      padding: '14px 18px',
                      background: item.read ? 'var(--bg-surface-secondary)' : 'rgba(53, 200, 232, 0.06)',
                      border: `1px solid ${item.read ? 'var(--border-color)' : 'rgba(53, 200, 232, 0.35)'}`,
                      borderRadius: '8px',
                      transition: 'all 0.2s ease',
                    }}
                  >
                    <div className="flex items-start gap-3" style={{ flex: 1 }}>
                      <div style={{ marginTop: '2px' }}>
                        {getNotificationIcon(item)}
                      </div>
                      <div style={{ flex: 1 }}>
                        <div className="flex items-center gap-2 flex-wrap">
                          <strong style={{ fontSize: '13.5px', color: 'var(--text-primary)' }}>
                            {item.title}
                          </strong>
                          {!item.read && (
                            <span style={{
                              fontSize: '10px',
                              padding: '1px 6px',
                              borderRadius: '4px',
                              background: 'var(--mr-cyan)',
                              color: '#08101E',
                              fontWeight: 700,
                            }}>
                              NEW
                            </span>
                          )}
                          {item.relatedRouteId && (
                            <span className="order-tag">{item.relatedRouteId}</span>
                          )}
                          {item.relatedOrderId && (
                            <span className="order-tag" style={{ color: 'var(--mr-cyan)' }}>{item.relatedOrderId}</span>
                          )}
                        </div>

                        <p style={{ fontSize: '12.5px', color: 'var(--text-secondary)', margin: '4px 0 0 0' }}>
                          {item.message}
                        </p>
                      </div>
                    </div>

                    <div className="flex items-center gap-3">
                      <span style={{ fontSize: '11px', color: 'var(--text-muted)', whiteSpace: 'nowrap' }}>
                        {item.time}
                      </span>
                      {!item.read && (
                        <button
                          type="button"
                          onClick={() => handleMarkSingleRead(item.id)}
                          disabled={markingId === item.id}
                          style={{
                            background: 'transparent',
                            border: '1px solid var(--border-color)',
                            borderRadius: '4px',
                            padding: '3px 8px',
                            fontSize: '11px',
                            color: 'var(--mr-cyan)',
                            cursor: 'pointer',
                          }}
                        >
                          Mark Read
                        </button>
                      )}
                    </div>
                  </motion.div>
                ))
              )}
            </div>
          </div>
    </ManagerShell>
  );
};

export default NotificationsPage;
