import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  Truck,
  Package,
  Activity,
  CheckCircle2,
  Building2,
  Sparkles,
  Layers,
  MapPin,
  RefreshCw,
  Plus,
  Clock,
  Send,
  AlertTriangle,
  Users,
  Compass,
  ArrowUpRight,
  TrendingUp,
  ShieldCheck,
  ChevronRight,
} from 'lucide-react';
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  Cell,
} from 'recharts';
import { ManagerShell } from '../components/layout/ManagerShell';
import { PageHeader, SectionHeader } from '../components/layout/PageHeader';
import { MetricCard } from '../components/common/MetricCard';
import { StatusBadge } from '../components/common/StatusBadge';
import { DataTable } from '../components/layout/DataTable';
import { PrimaryButton, SecondaryButton } from '../components/common/PrimaryButton';
import { Modal, Drawer } from '../components/layout/Modal';
import { ConfirmationDialog } from '../components/common/ConfirmationDialog';
import { PharmacyMap } from '../components/maps/PharmacyMap';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../hooks/useToast';
import { DEV_WAREHOUSE, DEV_PHARMACIES } from '../fixtures/pharmaciesData';
import { DEV_ORDERS } from '../fixtures/ordersData';
import { DEV_VEHICLES, DEV_DRIVERS } from '../fixtures/fleetData';
import './managerDashboard.css';

// Hourly delivery workload chart data (Hubballi–Dharwad transit curve)
const DELIVERY_TIMELINE_DATA = [
  { hour: '08:00', orders: 0, completed: 0, capacityUsed: 10 },
  { hour: '09:00', orders: 3, completed: 0, capacityUsed: 35 },
  { hour: '10:00', orders: 6, completed: 1, capacityUsed: 65 },
  { hour: '11:00', orders: 5, completed: 1, capacityUsed: 80 },
  { hour: '12:00', orders: 4, completed: 0, capacityUsed: 75 },
  { hour: '13:00', orders: 3, completed: 0, capacityUsed: 60 },
  { hour: '14:00', orders: 2, completed: 0, capacityUsed: 45 },
  { hour: '15:00', orders: 2, completed: 0, capacityUsed: 30 },
  { hour: '16:00', orders: 1, completed: 0, capacityUsed: 15 },
];

// Fleet capacity and loaded utilization
const FLEET_UTILIZATION_DATA = [
  { name: 'Cargo Auto', capacity: 400, loaded: 140, fill: '#35C8E8', reg: 'KA-25-EA-1001' },
  { name: 'Mini Tempo', capacity: 1000, loaded: 420, fill: '#3978F6', reg: 'KA-25-TB-2002' },
  { name: 'Delivery Truck', capacity: 2500, loaded: 950, fill: '#20C997', reg: 'KA-25-TC-3003' },
];

export const ManagerDashboard = () => {
  const navigate = useNavigate();
  const { markAllNotificationsRead, addNotification } = useAuth();

  const [modalOpen, setModalOpen] = useState(false);
  const [replanDialogOpen, setReplanDialogOpen] = useState(false);
  const [selectedOrder, setSelectedOrder] = useState(null);
  const [selectedPharmacy, setSelectedPharmacy] = useState(null);
  const [drawerOpen, setDrawerOpen] = useState(false);
  const { toasts, showToast, dismissToast } = useToast();
  const [solverRunning, setSolverRunning] = useState(false);

  // Compute live KPIs from fixtures
  const totalOrders = DEV_ORDERS.length;
  const pendingOrders = DEV_ORDERS.filter((o) => o.status === 'PENDING').length;
  const scheduledOrders = DEV_ORDERS.filter((o) => o.status === 'SCHEDULED').length;
  const inTransitOrders = DEV_ORDERS.filter((o) => o.status === 'IN_TRANSIT').length;
  const deliveredOrders = DEV_ORDERS.filter((o) => o.status === 'DELIVERED').length;
  const availableDrivers = DEV_DRIVERS.filter((d) => d.status !== 'OFF_DUTY').length;
  const availableVehicles = DEV_VEHICLES.filter((v) => v.status !== 'MAINTENANCE').length;

  const handleTriggerReplan = () => {
    setReplanDialogOpen(true);
  };

  const handleExecuteOptimization = () => {
    setReplanDialogOpen(false);
    setSolverRunning(true);
    showToast('Engine 2 (DAA) Invoked', 'Checking vehicle capacities and pharmacy time windows...', 'info');

    setTimeout(() => {
      setSolverRunning(false);
      showToast('Optimization Feasible', 'Schedule generated for 3 vehicles from Central Warehouse in 1.14s.', 'success');
      addNotification({
        title: 'Schedule Re-optimized',
        message: 'Engine 2 completed VRPTW solver with 0 unassigned orders.',
        type: 'success',
      });
    }, 1600);
  };

  const handleOrderRowClick = (order) => {
    setSelectedOrder(order);
    setSelectedPharmacy(null);
    setDrawerOpen(true);
  };

  const handleMapPharmacySelect = (pharmacy) => {
    setSelectedPharmacy(pharmacy);
    setSelectedOrder(null);
    setDrawerOpen(true);
  };

  const recentOrdersColumns = [
    { key: 'id', header: 'Order Ref', width: '100px', sortable: true },
    { key: 'pharmacyName', header: 'Destination Pharmacy', sortable: true },
    {
      key: 'totalWeightKg',
      header: 'Total Weight',
      width: '120px',
      sortable: true,
      render: (val) => `${val.toFixed(1)} kg`,
    },
    { key: 'timeWindowFormatted', header: 'Time Window', sortable: true },
    {
      key: 'priority',
      header: 'Priority',
      sortable: true,
      render: (val) => (
        <span className={`mr-priority-tag priority-${val.toLowerCase()}`}>
          {val.replace('_', ' ')}
        </span>
      ),
    },
    {
      key: 'status',
      header: 'Status',
      sortable: true,
      render: (val) => <StatusBadge status={val} pulse={val === 'IN_TRANSIT'} />,
    },
  ];

  return (
    <ManagerShell
      toasts={toasts}
      onDismissToast={dismissToast}
      onTriggerReplan={handleTriggerReplan}
      onOpenNewOrder={() => navigate('/manager/orders')}
    >
      <PageHeader
            title="Logistics Command Centre"
            subtitle="Real-time telemetry, constraint-based route supervision, and multi-pharmacy dispatch across Hubballi–Dharwad."
            badge={<StatusBadge status="success" label="Warehouse Active • Single Hub" pulse />}
            actions={
              <div className="flex gap-2">
                <SecondaryButton
                  size="sm"
                  variant="outline"
                  icon={RefreshCw}
                  loading={solverRunning}
                  onClick={handleTriggerReplan}
                >
                  Re-plan Schedule
                </SecondaryButton>
                <PrimaryButton
                  size="sm"
                  variant="cyan"
                  icon={Sparkles}
                  loading={solverRunning}
                  onClick={() => navigate('/manager/scheduler')}
                >
                  Schedule Generator
                </PrimaryButton>
              </div>
            }
          />

          {/* 1. TOP STATS ROW: TOTAL, PENDING, SCHEDULED, DELIVERED, DRIVERS, VEHICLES */}
          <div className="grid-cols-4 mb-6" style={{ marginBottom: 'var(--mr-space-6)' }}>
            <MetricCard
              title="Total Orders"
              value={totalOrders}
              unit="Sample Ingestion"
              change={`${pendingOrders} Pending`}
              changeType="neutral"
              icon={Package}
              accentColor="cyan"
              subtitle="Distributed to 5 Hubballi–Dharwad Pharmacies"
              onClick={() => navigate('/manager/orders')}
            />
            <MetricCard
              title="Active In Transit"
              value={inTransitOrders + scheduledOrders}
              unit="Orders on Road"
              change={`${inTransitOrders} En Route`}
              changeType="positive"
              icon={Truck}
              accentColor="blue"
              subtitle="Cargo Auto & Mini Tempo Dispatched"
              onClick={() => navigate('/manager/routes')}
            />
            <MetricCard
              title="Available Drivers"
              value={`${availableDrivers} / ${DEV_DRIVERS.length}`}
              unit="Active Shifts"
              change="8-Hour Limit OK"
              changeType="positive"
              icon={Users}
              accentColor="success"
              subtitle="Rajesh K., Anand P., Suresh S."
              onClick={() => navigate('/manager/drivers')}
            />
            <MetricCard
              title="Fleet Readiness"
              value={`${availableVehicles} / ${DEV_VEHICLES.length}`}
              unit="Operational"
              change="100% Available"
              changeType="positive"
              icon={Activity}
              accentColor="warning"
              subtitle="Auto (400kg), Tempo (1000kg), Truck (2500kg)"
              onClick={() => navigate('/manager/vehicles')}
            />
          </div>

          {/* 2. CENTRAL WAREHOUSE INFO & INTERACTIVE MAP OVERVIEW ROW */}
          <div className="mr-overview-grid mb-6">
            {/* WAREHOUSE INFO CARD */}
            <div className="telemetry-card mr-warehouse-info-panel">
              <div className="flex items-center justify-between mb-3">
                <span className="mr-panel-tag">DISTRIBUTION HQ</span>
                <StatusBadge status="success" label="Active Hub" />
              </div>

              <div className="mr-wh-title-wrap">
                <div className="mr-wh-icon">
                  <Building2 size={24} />
                </div>
                <div>
                  <h3 className="mr-wh-name">{DEV_WAREHOUSE.name}</h3>
                  <span className="mr-wh-loc">{DEV_WAREHOUSE.corridor}</span>
                </div>
              </div>

              <p className="mr-wh-address">{DEV_WAREHOUSE.address}</p>

              <div className="mr-wh-specs-grid">
                <div className="spec-item">
                  <span className="label">GPS COORDINATES</span>
                  <strong>{DEV_WAREHOUSE.coordinates.lat}° N, {DEV_WAREHOUSE.coordinates.lng}° E</strong>
                </div>
                <div className="spec-item">
                  <span className="label">DISPATCH BAYS</span>
                  <strong>{DEV_WAREHOUSE.dispatchBays} Simultaneous Bays</strong>
                </div>
                <div className="spec-item">
                  <span className="label">OPERATING SHIFT</span>
                  <strong>{DEV_WAREHOUSE.operatingHours}</strong>
                </div>
                <div className="spec-item">
                  <span className="label">COLD-CHAIN STORAGE</span>
                  <strong className="text-cyan">{DEV_WAREHOUSE.coldChainCapacity}</strong>
                </div>
              </div>

              <div className="mr-wh-alert-bar">
                <ShieldCheck size={16} className="text-cyan" />
                <span>Strict Constraint: All delivery routes start from and return to this warehouse.</span>
              </div>
            </div>

            {/* INTERACTIVE LEAFLET PHARMACY MAP */}
            <div className="telemetry-card mr-map-preview-panel">
              <div className="flex items-center justify-between mb-3" style={{ padding: '0 4px' }}>
                <div>
                  <h3 style={{ fontSize: 'var(--mr-text-md)', color: 'var(--text-primary)', fontWeight: 'bold' }}>
                    Hubballi–Dharwad Route Topology
                  </h3>
                  <span style={{ fontSize: '11px', color: 'var(--text-secondary)' }}>
                    Central Warehouse + 5 Partner Pharmacies (Click pins to inspect)
                  </span>
                </div>
                <SecondaryButton
                  size="sm"
                  variant="subtle"
                  icon={ArrowUpRight}
                  onClick={() => navigate('/manager/pharmacies')}
                >
                  View All Pharmacies
                </SecondaryButton>
              </div>

              <PharmacyMap
                height="280px"
                selectedPharmacyId={selectedPharmacy?.id}
                onSelectPharmacy={handleMapPharmacySelect}
                showRoutes={true}
              />
            </div>
          </div>

          {/* 3. CHARTS ROW: DELIVERY PROGRESS TIMELINE & FLEET CAPACITY UTILIZATION */}
          <div className="mr-charts-grid mb-6">
            {/* HOURLY DISPATCH PROGRESS (AREA CHART) */}
            <div className="telemetry-card" style={{ padding: 'var(--mr-space-5)' }}>
              <div className="flex items-center justify-between mb-4">
                <div>
                  <h4 style={{ fontSize: 'var(--mr-text-sm)', fontWeight: 'bold', color: 'var(--text-primary)' }}>
                    Delivery Timeline & Capacity Flow
                  </h4>
                  <span style={{ fontSize: '11px', color: 'var(--text-secondary)' }}>
                    Hourly delivery demand curve across Hubballi–Dharwad transit windows
                  </span>
                </div>
                <span className="mr-chart-legend-badge">
                  <span className="legend-dot dot-cyan" /> Transit Demand (kg)
                </span>
              </div>

              <div style={{ width: '100%', height: '220px' }}>
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={DELIVERY_TIMELINE_DATA} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                    <defs>
                      <linearGradient id="areaGlow" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="5%" stopColor="#35C8E8" stopOpacity={0.4} />
                        <stop offset="95%" stopColor="#35C8E8" stopOpacity={0.0} />
                      </linearGradient>
                    </defs>
                    <CartesianGrid strokeDasharray="3 3" stroke="#263750" vertical={false} />
                    <XAxis dataKey="hour" stroke="#64748B" fontSize={11} tickLine={false} />
                    <YAxis stroke="#64748B" fontSize={11} tickLine={false} />
                    <Tooltip
                      contentStyle={{
                        background: '#111C2E',
                        border: '1px solid #263750',
                        borderRadius: '8px',
                        fontSize: '12px',
                        color: '#F0F4FC',
                      }}
                    />
                    <Area
                      type="monotone"
                      dataKey="capacityUsed"
                      name="Transit Load (%)"
                      stroke="#35C8E8"
                      strokeWidth={2.5}
                      fillOpacity={1}
                      fill="url(#areaGlow)"
                    />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </div>

            {/* FLEET CAPACITY UTILIZATION (BAR CHART) */}
            <div className="telemetry-card" style={{ padding: 'var(--mr-space-5)' }}>
              <div className="flex items-center justify-between mb-4">
                <div>
                  <h4 style={{ fontSize: 'var(--mr-text-sm)', fontWeight: 'bold', color: 'var(--text-primary)' }}>
                    Vehicle Capacity Utilization
                  </h4>
                  <span style={{ fontSize: '11px', color: 'var(--text-secondary)' }}>
                    Active payload vs rated capacity (kg)
                  </span>
                </div>
                <SecondaryButton
                  size="sm"
                  variant="ghost"
                  onClick={() => navigate('/manager/vehicles')}
                >
                  Manage Fleet →
                </SecondaryButton>
              </div>

              <div style={{ width: '100%', height: '220px' }}>
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={FLEET_UTILIZATION_DATA} margin={{ top: 10, right: 10, left: -10, bottom: 0 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#263750" vertical={false} />
                    <XAxis dataKey="name" stroke="#64748B" fontSize={11} tickLine={false} />
                    <YAxis stroke="#64748B" fontSize={11} tickLine={false} />
                    <Tooltip
                      contentStyle={{
                        background: '#111C2E',
                        border: '1px solid #263750',
                        borderRadius: '8px',
                        fontSize: '12px',
                        color: '#F0F4FC',
                      }}
                    />
                    <Bar dataKey="capacity" name="Max Capacity (kg)" fill="#263750" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="loaded" name="Loaded Payload (kg)" radius={[4, 4, 0, 0]}>
                      {FLEET_UTILIZATION_DATA.map((entry, index) => (
                        <Cell key={`cell-${index}`} fill={entry.fill} />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          {/* 4. RECENT ORDERS TABLE (TOP 5 ACTIVE) */}
          <div className="mb-6">
            <SectionHeader
              title="Recent Medicine Orders"
              subtitle="Latest orders registered from Hubballi Central Warehouse (Click any row to inspect details)"
              badge={<StatusBadge status="scheduled" label={`${DEV_ORDERS.length} Total Orders`} />}
              actions={
                <PrimaryButton
                  size="sm"
                  variant="cyan"
                  icon={Plus}
                  onClick={() => navigate('/manager/orders')}
                >
                  View All & Add Order
                </PrimaryButton>
              }
            />

            <DataTable
              columns={recentOrdersColumns}
              data={DEV_ORDERS.slice(0, 6)}
              keyField="id"
              onRowClick={handleOrderRowClick}
            />
          </div>

          {/* 5. RECENT ACTIVITY AUDIT TRAIL */}
          <div className="telemetry-card mb-6" style={{ padding: 'var(--mr-space-5)' }}>
            <SectionHeader
              title="Operational Activity & Event Feed"
              subtitle="Automated audit trail of delivery completions, constraint checks and dispatch actions"
              actions={
                <SecondaryButton
                  size="sm"
                  variant="ghost"
                  onClick={() => navigate('/manager/notifications')}
                >
                  View All Notifications
                </SecondaryButton>
              }
            />

            <div className="mr-activity-feed-list">
              <div className="mr-activity-item">
                <div className="activity-icon-wrap icon-success">
                  <CheckCircle2 size={16} />
                </div>
                <div className="activity-meta">
                  <div className="flex items-center justify-between">
                    <strong>Delivery Confirmed at KIMS LifeCare</strong>
                    <span className="activity-time">10:42 AM IST</span>
                  </div>
                  <p>Driver Rajesh Kumar (Cargo Auto KA-25-EA-1001) marked Order #MR-101 delivered.</p>
                </div>
              </div>

              <div className="mr-activity-item">
                <div className="activity-icon-wrap icon-info">
                  <Truck size={16} />
                </div>
                <div className="activity-meta">
                  <div className="flex items-center justify-between">
                    <strong>Route RT-HUB-01 Dispatched</strong>
                    <span className="activity-time">09:15 AM IST</span>
                  </div>
                  <p>Dispatched from Hubballi Central Warehouse for 3 stops in Hubballi City.</p>
                </div>
              </div>

              <div className="mr-activity-item">
                <div className="activity-icon-wrap icon-warning">
                  <Clock size={16} />
                </div>
                <div className="activity-meta">
                  <div className="flex items-center justify-between">
                    <strong>Time Window Check Active</strong>
                    <span className="activity-time">09:00 AM IST</span>
                  </div>
                  <p>All 5 partner pharmacy delivery windows verified against DAA schedule.</p>
                </div>
              </div>
            </div>
          </div>
      {/* RE-PLAN CONFIRMATION DIALOG */}
      <ConfirmationDialog
        isOpen={replanDialogOpen}
        title="Execute Dynamic Route Re-plan?"
        description="Engine 2 (DAA) will recalculate the optimal delivery sequence for all remaining undelivered orders while preserving already completed deliveries."
        confirmLabel="Re-plan Now"
        onConfirm={handleExecuteOptimization}
        onCancel={() => setReplanDialogOpen(false)}
      />

      {/* ORDER / PHARMACY INSPECTION DRAWER */}
      <Drawer
        isOpen={drawerOpen}
        onClose={() => setDrawerOpen(false)}
        title={selectedOrder ? `Order: ${selectedOrder.id}` : selectedPharmacy?.name || 'Inspection'}
        subtitle={selectedOrder ? selectedOrder.pharmacyName : `${selectedPharmacy?.city || ''} Partner Pharmacy`}
        footer={
          <PrimaryButton fullWidth variant="cyan" onClick={() => setDrawerOpen(false)}>
            Close Inspection Drawer
          </PrimaryButton>
        }
      >
        {selectedOrder && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--mr-space-4)' }}>
            <div className="flex items-center justify-between">
              <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>ORDER STATUS:</span>
              <StatusBadge status={selectedOrder.status} pulse={selectedOrder.status === 'IN_TRANSIT'} />
            </div>

            <div style={{ padding: '12px', background: 'var(--bg-surface-secondary)', borderRadius: '8px' }}>
              <span style={{ fontSize: '11px', color: 'var(--text-muted)', display: 'block' }}>DESTINATION PHARMACY:</span>
              <strong style={{ fontSize: '14px', color: 'var(--text-primary)', display: 'block', marginTop: '2px' }}>
                {selectedOrder.pharmacyName} ({selectedOrder.city})
              </strong>
              <span style={{ fontSize: '12px', color: 'var(--text-secondary)' }}>Time Window: {selectedOrder.timeWindowFormatted}</span>
            </div>

            <div style={{ padding: '12px', background: 'var(--bg-surface-secondary)', borderRadius: '8px' }}>
              <span style={{ fontSize: '11px', color: 'var(--mr-cyan)', fontWeight: 'bold', display: 'block', marginBottom: '6px' }}>
                MEDICINE ITEMS ({selectedOrder.items?.length || 0}):
              </span>
              {selectedOrder.items?.map((item) => (
                <div key={item.id} style={{ display: 'flex', justifyContent: 'space-between', fontSize: '12.5px', marginBottom: '4px' }}>
                  <span style={{ color: 'var(--text-primary)' }}>• {item.name} (x{item.quantity})</span>
                  <span style={{ color: 'var(--text-secondary)' }}>{item.totalWeightKg} kg</span>
                </div>
              ))}
              <div style={{ borderTop: '1px solid var(--border-color)', marginTop: '8px', paddingTop: '6px', display: 'flex', justifyContent: 'space-between', fontWeight: 'bold' }}>
                <span style={{ color: 'var(--text-primary)' }}>Total Demand Weight:</span>
                <span style={{ color: 'var(--mr-cyan)' }}>{selectedOrder.totalWeightKg.toFixed(1)} kg</span>
              </div>
            </div>

            <div style={{ padding: '12px', background: 'var(--bg-surface-secondary)', borderRadius: '8px' }}>
              <span style={{ fontSize: '11px', color: 'var(--text-muted)', display: 'block' }}>ASSIGNED VEHICLE & DRIVER:</span>
              <span style={{ fontSize: '13px', color: 'var(--text-primary)', fontWeight: 'bold' }}>
                {selectedOrder.assignedVehicleName || 'Pending Solver Assignment'}
              </span>
              {selectedOrder.assignedDriverName && (
                <span style={{ fontSize: '12px', color: 'var(--text-secondary)', display: 'block', marginTop: '2px' }}>
                  Driver: {selectedOrder.assignedDriverName}
                </span>
              )}
            </div>

            {selectedOrder.notes && (
              <p style={{ fontSize: '12px', color: 'var(--text-muted)', fontStyle: 'italic' }}>
                Notes: {selectedOrder.notes}
              </p>
            )}
          </div>
        )}

        {selectedPharmacy && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--mr-space-4)' }}>
            <div className="flex items-center justify-between">
              <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>GPS STATUS:</span>
              <StatusBadge status="success" label="VERIFIED GPS" />
            </div>

            <div style={{ padding: '12px', background: 'var(--bg-surface-secondary)', borderRadius: '8px' }}>
              <strong style={{ fontSize: '14px', color: 'var(--text-primary)' }}>{selectedPharmacy.name}</strong>
              <p style={{ fontSize: '12px', color: 'var(--text-secondary)', marginTop: '4px' }}>{selectedPharmacy.address}</p>
            </div>

            <div className="grid-cols-2">
              <div style={{ padding: '10px', background: 'var(--bg-surface-secondary)', borderRadius: '8px' }}>
                <span style={{ fontSize: '10px', color: 'var(--text-muted)' }}>DELIVERY WINDOW:</span>
                <p style={{ fontSize: '12px', color: 'var(--mr-cyan)', fontWeight: 'bold' }}>{selectedPharmacy.deliveryWindowFormatted}</p>
              </div>
              <div style={{ padding: '10px', background: 'var(--bg-surface-secondary)', borderRadius: '8px' }}>
                <span style={{ fontSize: '10px', color: 'var(--text-muted)' }}>CONTACT PERSON:</span>
                <p style={{ fontSize: '12px', color: 'var(--text-primary)', fontWeight: 'bold' }}>{selectedPharmacy.contactPerson}</p>
              </div>
            </div>

            <div style={{ padding: '12px', background: 'var(--bg-surface-secondary)', borderRadius: '8px' }}>
              <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>PHONE CONTACT:</span>
              <p style={{ fontSize: '13px', color: 'var(--mr-cyan)', fontWeight: 'bold' }}>{selectedPharmacy.phone}</p>
            </div>
          </div>
        )}
      </Drawer>
    </ManagerShell>
  );
};

export default ManagerDashboard;
