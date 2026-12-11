import React, { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  Activity,
  CheckCircle2,
  Clock,
  Truck,
  AlertTriangle,
  Building2,
  Navigation,
  Sparkles,
  Layers,
  RefreshCw,
  PackageCheck,
  FileText,
  UserCheck,
} from 'lucide-react';
import { ManagerShell } from '../components/layout/ManagerShell';
import { PageHeader, SectionHeader } from '../components/layout/PageHeader';
import { StatusBadge } from '../components/common/StatusBadge';
import { MetricCard } from '../components/common/MetricCard';
import { PrimaryButton, SecondaryButton } from '../components/common/PrimaryButton';
import { computeDeliveryProgressSummary } from '../utils/logisticsFormatters';
import { dashboardService } from '../services';

export const DeliveryMonitoringPage = () => {
  const navigate = useNavigate();

  const [monitoringData, setMonitoringData] = useState({
    assigned_deliveries: 0,
    completed_deliveries: 0,
    pending_deliveries: 0,
    total_orders: 0,
    active_routes_progress: [],
    latest_activity: [],
  });
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);

  const fetchMonitoring = useCallback(async () => {
    try {
      const res = await dashboardService.getMonitoring();
      if (res) {
        setMonitoringData(res);
      }
    } catch (err) {
      console.warn('Delivery monitoring data notice:', err.message);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    fetchMonitoring();
    const interval = setInterval(fetchMonitoring, 8000);

    const handleLiveEvent = () => fetchMonitoring();
    window.addEventListener('mediroute:event', handleLiveEvent);

    return () => {
      clearInterval(interval);
      window.removeEventListener('mediroute:event', handleLiveEvent);
    };
  }, [fetchMonitoring]);

  const handleRefresh = () => {
    setRefreshing(true);
    fetchMonitoring();
  };

  const { assigned, completed, pending, total, completionRate } =
    computeDeliveryProgressSummary(monitoringData);

  return (
    <ManagerShell
      onTriggerReplan={() => navigate('/manager/scheduler')}
      onOpenNewOrder={() => navigate('/manager/orders')}
    >
          <PageHeader
            title="Real-Time Delivery Monitoring"
            subtitle="Operational command center tracking assigned medicine consignments, courier progression, and proof-of-delivery handovers."
            badge={<StatusBadge status="in_transit" label="Live Fleet Telemetry (MySQL)" pulse />}
            breadcrumbs={[
              { label: 'Command Centre', href: '/manager' },
              { label: 'Delivery Monitoring' },
            ]}
            actions={
              <SecondaryButton
                size="md"
                variant="outline"
                icon={RefreshCw}
                onClick={handleRefresh}
                disabled={refreshing}
              >
                {refreshing ? 'Syncing...' : 'Refresh Telemetry'}
              </SecondaryButton>
            }
          />

          {/* 4 CORE DELIVERY TELEMETRY METRIC CARDS (Section 6) */}
          <div className="grid-cols-4 mb-6">
            <MetricCard
              title="Assigned Deliveries"
              value={String(assigned)}
              unit="Active Orders"
              change="Dispatched to Fleet"
              changeType="positive"
              icon={PackageCheck}
              accentColor="cyan"
              subtitle="Scheduled on active DAA routes"
            />
            <MetricCard
              title="Completed Deliveries"
              value={String(completed)}
              unit="Handed Over"
              change={`${completionRate}% Completed`}
              changeType="positive"
              icon={CheckCircle2}
              accentColor="success"
              subtitle="Signed by chief receiving pharmacists"
            />
            <MetricCard
              title="Pending Deliveries"
              value={String(pending)}
              unit="Orders Awaiting"
              change="Warehouse Queue"
              changeType="neutral"
              icon={Clock}
              accentColor="warning"
              subtitle="Staged at Central Warehouse (APMC Amargol)"
            />
            <MetricCard
              title="Active Delivery Routes"
              value={String(monitoringData.active_routes_progress.length)}
              unit="Couriers on Duty"
              change="Hubballi–Dharwad"
              changeType="positive"
              icon={Truck}
              accentColor="blue"
              subtitle="Twin-city corridor transit"
            />
          </div>

          {/* DRIVER ROUTE PROGRESS SECTION (Section 6) */}
          <div className="telemetry-card mb-6" style={{ padding: 'var(--mr-space-5)' }}>
            <SectionHeader
              title="Driver Route Progression"
              subtitle="Real-time stop completion percentage per vehicle and next destination pharmacy"
            />

            <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--mr-space-4)' }}>
              {monitoringData.active_routes_progress.length === 0 ? (
                <div style={{ padding: '32px', textAlign: 'center', color: 'var(--text-muted)' }}>
                  <Truck size={32} style={{ margin: '0 auto 12px', opacity: 0.3 }} />
                  <p>No active delivery routes currently staged in MySQL database.</p>
                  <PrimaryButton
                    size="sm"
                    variant="cyan"
                    onClick={() => navigate('/manager/scheduler')}
                    style={{ marginTop: '12px' }}
                  >
                    Generate Optimised Schedule
                  </PrimaryButton>
                </div>
              ) : (
                monitoringData.active_routes_progress.map((route) => {
                  const isDone = route.remaining_stops === 0;

                  return (
                    <div
                      key={route.route_id}
                      style={{
                        padding: '16px',
                        background: 'var(--bg-surface-secondary)',
                        border: '1px solid var(--border-color)',
                        borderRadius: '8px',
                      }}
                    >
                      <div className="flex items-center justify-between mb-2">
                        <div className="flex items-center gap-2">
                          <Truck size={18} className="text-cyan" />
                          <strong style={{ fontSize: '14px', color: 'var(--text-primary)' }}>
                            {route.vehicle_name} ({route.registration_number}) — Driver: {route.driver_name}
                          </strong>
                          <span className="order-tag">{route.route_id}</span>
                        </div>
                        <StatusBadge
                          status={isDone ? 'delivered' : 'in_transit'}
                          label={isDone ? 'Route Completed' : `Next: ${route.next_pharmacy}`}
                          pulse={!isDone}
                        />
                      </div>

                      <div className="flex items-center justify-between" style={{ fontSize: '12px', color: 'var(--text-secondary)', marginBottom: '8px' }}>
                        <span>
                          Stops Completed: <strong>{route.completed_stops} / {route.total_stops}</strong>
                          {' '}({route.remaining_stops} Remaining)
                        </span>
                        <span>
                          Distance: <strong>{route.total_distance_km} km</strong> • Next Destination: <strong style={{ color: 'var(--mr-cyan)' }}>{route.next_pharmacy}</strong>
                        </span>
                      </div>

                      {/* Progression Bar */}
                      <div style={{ height: '7px', background: '#111C2E', borderRadius: '4px', overflow: 'hidden' }}>
                        <div
                          style={{
                            width: `${route.progress_percent}%`,
                            height: '100%',
                            background: isDone ? 'var(--mr-status-success)' : 'linear-gradient(90deg, #35C8E8 0%, #20C997 100%)',
                            transition: 'width 0.4s ease',
                          }}
                        />
                      </div>
                    </div>
                  );
                })
              )}
            </div>
          </div>

          {/* LATEST COMPLETION ACTIVITY (Section 6) */}
          <div className="telemetry-card" style={{ padding: 'var(--mr-space-5)' }}>
            <SectionHeader
              title="Latest Delivery Handover Activity"
              subtitle="Permanent audit trail recorded upon driver handover sign-off (MySQL delivery_history)"
            />

            <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--mr-space-3)' }}>
              {monitoringData.latest_activity.length === 0 ? (
                <div style={{ padding: '24px', textAlign: 'center', color: 'var(--text-muted)' }}>
                  <PackageCheck size={28} style={{ margin: '0 auto 8px', opacity: 0.3 }} />
                  <p>No delivery handovers recorded yet for current operational cycle.</p>
                </div>
              ) : (
                monitoringData.latest_activity.map((item) => (
                  <div
                    key={item.history_id}
                    style={{
                      display: 'flex',
                      alignItems: 'flex-start',
                      justifyContent: 'space-between',
                      padding: '12px 16px',
                      background: 'var(--bg-surface-secondary)',
                      border: '1px solid var(--border-color)',
                      borderRadius: '8px',
                    }}
                  >
                    <div className="flex items-start gap-3">
                      <div style={{ color: 'var(--mr-status-success)', marginTop: '2px' }}>
                        <CheckCircle2 size={18} />
                      </div>
                      <div>
                        <div className="flex items-center gap-2">
                          <strong style={{ fontSize: '13px', color: 'var(--text-primary)' }}>
                            {item.pharmacy_name}
                          </strong>
                          <span className="order-tag">{item.order_id}</span>
                          <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>({item.route_id})</span>
                        </div>
                        <p style={{ fontSize: '12px', color: 'var(--text-secondary)', margin: '2px 0 0 0' }}>
                          Delivered by <strong>{item.driver_name}</strong> • Handed to <strong>{item.recipient_name}</strong>
                          {item.delivery_notes ? ` • Note: "${item.delivery_notes}"` : ''}
                        </p>
                      </div>
                    </div>
                    <div style={{ textAlign: 'right' }}>
                      <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
                        {item.delivered_at_str}
                      </span>
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>
    </ManagerShell>
  );
};

export default DeliveryMonitoringPage;
