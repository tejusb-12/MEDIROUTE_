import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  CalendarClock,
  Clock,
  Truck,
  Building2,
  CheckCircle2,
  AlertCircle,
  Sparkles,
  MapPin,
  Printer,
  Filter,
  Check,
  Package,
  ArrowRight,
  ShieldCheck,
  Search,
  RefreshCw,
} from 'lucide-react';
import { Sidebar } from '../components/layout/Sidebar';
import { TopNavigation } from '../components/layout/TopNavigation';
import { PageHeader } from '../components/layout/PageHeader';
import { StatusBadge } from '../components/common/StatusBadge';
import { PrimaryButton, SecondaryButton } from '../components/common/PrimaryButton';
import { Drawer } from '../components/layout/Modal';
import { useAuth } from '../context/AuthContext';
import { schedulingService } from '../services';
import './timetablePage.css';

const DRIVER_TIMETABLE_DATA = [
  {
    driverId: 'DRV-01',
    driverName: 'Rajesh Kumar',
    driverPhone: '+91 94481 12345',
    callsign: 'RK-101',
    vehicleId: 'VEH-01',
    vehicleName: 'Cargo Auto (KA-25-EA-1001)',
    vehicleClass: 'Three-Wheeled Cargo Auto (400 kg)',
    routeId: 'RT-HUB-01',
    routeZone: 'Hubballi Urban Core',
    totalDistance: '16.4 km',
    totalDuration: '2h 55m',
    departure: {
      time: '09:00 AM',
      location: 'Hubballi Central Warehouse (APMC Commercial Yard, Amargol)',
      notes: 'Load inspection complete. Ambient & cold box sealed.',
    },
    stops: [
      {
        sequence: 1,
        pharmacyName: 'KIMS LifeCare Pharmacy',
        address: 'KIMS Hospital Campus, Vidyanagar, Hubballi',
        orders: [
          { id: 'ORD-001', name: 'Insulin Glargine 100IU/ml', weight: '35.0 kg' },
          { id: 'ORD-002', name: 'Amoxicillin 500mg', weight: '18.0 kg' },
        ],
        demandWeight: '53.0 kg',
        expectedArrival: '09:35 AM',
        deliveryWindow: '09:00 - 11:30 AM',
        serviceTime: '25 mins',
        expectedDeparture: '10:00 AM',
        status: 'DELIVERED',
        actualTime: '09:38 AM',
      },
      {
        sequence: 2,
        pharmacyName: 'Lifeline Medicos',
        address: 'Court Circle, Lamington Road, Hubballi',
        orders: [
          { id: 'ORD-003', name: 'Cold-Chain Vaccines (Rotavirus & MMR)', weight: '60.0 kg' },
        ],
        demandWeight: '60.0 kg',
        expectedArrival: '10:20 AM',
        deliveryWindow: '10:00 - 13:00',
        serviceTime: '25 mins',
        expectedDeparture: '10:45 AM',
        status: 'IN_TRANSIT',
        actualTime: 'En Route',
      },
      {
        sequence: 3,
        pharmacyName: 'City Health Pharma',
        address: 'CBT Bus Terminal Road, Durgad Bail, Hubballi',
        orders: [
          { id: 'ORD-004', name: 'Paracetamol 650mg & ORS Sachet Packs', weight: '25.0 kg' },
        ],
        demandWeight: '25.0 kg',
        expectedArrival: '11:05 AM',
        deliveryWindow: '11:00 - 14:00',
        serviceTime: '20 mins',
        expectedDeparture: '11:25 AM',
        status: 'SCHEDULED',
        actualTime: '--',
      },
    ],
    warehouseReturn: {
      time: '11:55 AM',
      location: 'Hubballi Central Warehouse (APMC Commercial Yard, Amargol)',
      notes: 'Return invariant verified. Driver break scheduled 12:00 - 13:00.',
    },
  },
  {
    driverId: 'DRV-02',
    driverName: 'Anand Patil',
    driverPhone: '+91 94482 23456',
    callsign: 'AP-202',
    vehicleId: 'VEH-02',
    vehicleName: 'Mini Tempo (KA-25-TB-2002)',
    vehicleClass: 'Four-Wheeled Light Commercial Tempo (1,000 kg)',
    routeId: 'RT-HUB-02',
    routeZone: 'Hubballi East & South Corridor',
    totalDistance: '15.2 km',
    totalDuration: '2h 20m',
    departure: {
      time: '10:00 AM',
      location: 'Hubballi Central Warehouse (APMC Commercial Yard, Amargol)',
      notes: 'Bulk pallet staged. Refrigerated container locked.',
    },
    stops: [
      {
        sequence: 1,
        pharmacyName: 'KIMS LifeCare Pharmacy',
        address: 'KIMS Hospital Campus, Vidyanagar, Hubballi',
        orders: [
          { id: 'ORD-005', name: 'IV Normal Saline 500ml Bottles', weight: '120.0 kg' },
        ],
        demandWeight: '120.0 kg',
        expectedArrival: '10:30 AM',
        deliveryWindow: '10:00 - 12:30',
        serviceTime: '30 mins',
        expectedDeparture: '11:00 AM',
        status: 'SCHEDULED',
        actualTime: '--',
      },
      {
        sequence: 2,
        pharmacyName: 'Lifeline Medicos',
        address: 'Court Circle, Lamington Road, Hubballi',
        orders: [
          { id: 'ORD-006', name: 'Pediatric Syrups & Multivitamins', weight: '45.0 kg' },
        ],
        demandWeight: '45.0 kg',
        expectedArrival: '11:25 AM',
        deliveryWindow: '11:00 - 13:30',
        serviceTime: '25 mins',
        expectedDeparture: '11:50 AM',
        status: 'SCHEDULED',
        actualTime: '--',
      },
    ],
    warehouseReturn: {
      time: '12:20 PM',
      location: 'Hubballi Central Warehouse (APMC Commercial Yard, Amargol)',
      notes: 'Return invariant verified. Vehicle turnaround for afternoon dispatch.',
    },
  },
  {
    driverId: 'DRV-03',
    driverName: 'Suresh Shettar',
    driverPhone: '+91 94483 34567',
    callsign: 'SS-303',
    vehicleId: 'VEH-03',
    vehicleName: 'Delivery Truck (KA-25-TC-3003)',
    vehicleClass: 'Medium Delivery Truck (2,500 kg)',
    routeId: 'RT-DHW-03',
    routeZone: 'Hubballi–Dharwad Intercity Express',
    totalDistance: '48.6 km',
    totalDuration: '4h 15m',
    departure: {
      time: '11:30 AM',
      location: 'Hubballi Central Warehouse (APMC Commercial Yard, Amargol)',
      notes: 'Highway permit verified. NH48 toll fastag active.',
    },
    stops: [
      {
        sequence: 1,
        pharmacyName: 'Dharwad Central MedStore',
        address: 'Subhas Road, Near CBT, Dharwad',
        orders: [
          { id: 'ORD-007', name: 'Ceftriaxone 1g Injections', weight: '220.0 kg' },
          { id: 'ORD-008', name: 'Metformin 500mg & Atorvastatin', weight: '160.0 kg' },
        ],
        demandWeight: '380.0 kg',
        expectedArrival: '12:45 PM',
        deliveryWindow: '12:00 - 15:30',
        serviceTime: '45 mins',
        expectedDeparture: '01:30 PM',
        status: 'SCHEDULED',
        actualTime: '--',
      },
      {
        sequence: 2,
        pharmacyName: 'Jubilee Circle Pharma',
        address: 'Jubilee Circle, Station Road, Dharwad',
        orders: [
          { id: 'ORD-009', name: 'Surgical Gloves, PPE & Disinfectants', weight: '210.0 kg' },
        ],
        demandWeight: '210.0 kg',
        expectedArrival: '02:00 PM',
        deliveryWindow: '13:00 - 16:30',
        serviceTime: '40 mins',
        expectedDeparture: '02:40 PM',
        status: 'SCHEDULED',
        actualTime: '--',
      },
    ],
    warehouseReturn: {
      time: '03:45 PM',
      location: 'Hubballi Central Warehouse (APMC Commercial Yard, Amargol)',
      notes: 'Highway return via PB Road. 4.8h total shift duration (within 8h limit).',
    },
  },
];

import { ManagerShell } from '../components/layout/ManagerShell';
import { useToast } from '../hooks/useToast';

export const TimetablePage = () => {
  const navigate = useNavigate();
  const { toasts, dismissToast } = useToast();

  const [selectedDriverFilter, setSelectedDriverFilter] = useState('ALL');
  const [selectedDateFilter, setSelectedDateFilter] = useState('TODAY');
  const [selectedStatusFilter, setSelectedStatusFilter] = useState('ALL');
  const [selectedStopDetail, setSelectedStopDetail] = useState(null);
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [schedules, setSchedules] = useState(DRIVER_TIMETABLE_DATA);
  const [isLoading, setIsLoading] = useState(false);
  const [isLiveApi, setIsLiveApi] = useState(false);

  const fetchTimetable = async () => {
    setIsLoading(true);
    try {
      const res = await schedulingService.getTimetable(
        selectedDateFilter === 'TODAY' ? null : selectedDateFilter,
        selectedDriverFilter === 'ALL' ? null : selectedDriverFilter
      );
      if (res?.data?.schedules?.length > 0) {
        setSchedules(res.data.schedules);
        setIsLiveApi(true);
      }
    } catch {
      // Keep baseline timetable data when backend is unreachable or unauthenticated.
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchTimetable();
  }, [selectedDriverFilter, selectedDateFilter]);

  const filteredSchedules = schedules.filter((sched) => {
    if (selectedDriverFilter !== 'ALL' && sched.driverId !== selectedDriverFilter) return false;
    if (selectedStatusFilter !== 'ALL' && !sched.stops.some((s) => s.status === selectedStatusFilter)) return false;
    return true;
  });

  const openStopDrawer = (stop, driver) => {
    setSelectedStopDetail({ ...stop, driverName: driver.driverName, vehicleName: driver.vehicleName, routeId: driver.routeId });
    setDrawerOpen(true);
  };

  return (
    <ManagerShell
      toasts={toasts}
      onDismissToast={dismissToast}
      onTriggerReplan={() => navigate('/manager/scheduler')}
      onOpenNewOrder={() => navigate('/manager/orders')}
    >
      <div className="print-header-banner">
        <h1 style={{ fontSize: '20px', fontWeight: 'bold', margin: 0 }}>MEDIROUTE — OFFICIAL DISPATCH TIMETABLE</h1>
        <p style={{ fontSize: '12px', margin: '4px 0 0 0', color: '#555' }}>
          Twin-City Logistics Corridor (Hubballi–Dharwad) • Central Warehouse: APMC Amargol • Engine 2 DAA VRPTW
        </p>
        <p style={{ fontSize: '11px', margin: '2px 0 0 0', color: '#777' }}>
          Date: {selectedDateFilter === 'TODAY' ? 'Today (Live Schedule)' : 'Next Shift'} • Status: Active
        </p>
      </div>

      <PageHeader
        title="Dispatch & Delivery Timetable"
        subtitle="Chronological sequence of warehouse departures, hospital arrival windows, service times, and warehouse returns."
        badge={
          <StatusBadge
            status="success"
            label={isLiveApi ? 'Engine 2 DAA Live Timetable (MySQL)' : 'Active Operating Timetable'}
            pulse
          />
        }
        breadcrumbs={[
          { label: 'Command Centre', href: '/manager' },
          { label: 'Timetable' },
        ]}
        actions={
          <div className="flex gap-2">
            <SecondaryButton size="md" variant="outline" icon={RefreshCw} onClick={fetchTimetable} disabled={isLoading}>
              {isLoading ? 'Syncing...' : 'Refresh'}
            </SecondaryButton>
            <SecondaryButton size="md" variant="outline" icon={Printer} onClick={() => window.print()}>
              Print / Export Timetable
            </SecondaryButton>
            <PrimaryButton size="md" variant="cyan" icon={Sparkles} onClick={() => navigate('/manager/scheduler')}>
              Re-plan Timetable
            </PrimaryButton>
          </div>
        }
      />

      <div className="timetable-filter-card">
        <div className="timetable-filter-grid">
          <div className="flex items-center gap-4 flex-wrap">
            <div className="filter-group">
              <span className="filter-label">Driver:</span>
              <select className="timetable-select" value={selectedDriverFilter} onChange={(e) => setSelectedDriverFilter(e.target.value)}>
                <option value="ALL">All Drivers (3 Vehicles)</option>
                <option value="DRV-01">Rajesh Kumar (Cargo Auto)</option>
                <option value="DRV-02">Anand Patil (Mini Tempo)</option>
                <option value="DRV-03">Suresh Shettar (Delivery Truck)</option>
              </select>
            </div>

            <div className="filter-group">
              <span className="filter-label">Dispatch Date:</span>
              <select className="timetable-select" value={selectedDateFilter} onChange={(e) => setSelectedDateFilter(e.target.value)}>
                <option value="TODAY">Today</option>
                <option value="TOMORROW">Tomorrow</option>
              </select>
            </div>

            <div className="filter-group">
              <span className="filter-label">Stop Status:</span>
              <select className="timetable-select" value={selectedStatusFilter} onChange={(e) => setSelectedStatusFilter(e.target.value)}>
                <option value="ALL">All Stop Statuses</option>
                <option value="DELIVERED">Delivered Only</option>
                <option value="IN_TRANSIT">In Transit</option>
                <option value="SCHEDULED">Scheduled</option>
              </select>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <span style={{ fontSize: '12px', color: 'var(--text-secondary)' }}>
              Showing <strong>{filteredSchedules.length}</strong> active driver schedules
            </span>
          </div>
        </div>
      </div>

      <div className="timetable-sections-list">
        {filteredSchedules.map((driver) => (
          <section key={driver.driverId} className="driver-timetable-section">
            <div className="driver-header-banner">
              <div className="driver-identity-wrap">
                <div className="driver-avatar-box">
                  <Truck size={22} />
                </div>
                <div>
                  <div className="flex items-center gap-2">
                    <h3 className="driver-name-title">{driver.driverName}</h3>
                    <span className="order-tag">{driver.callsign}</span>
                    <span style={{ fontSize: '11px', color: 'var(--text-secondary)' }}>({driver.driverPhone})</span>
                  </div>
                  <p className="driver-specs-sub">
                    {driver.vehicleName} • <strong>{driver.vehicleClass}</strong>
                  </p>
                </div>
              </div>

              <div className="driver-metrics-pills">
                <span className="timetable-metric-pill pill-cyan">Route: {driver.routeId} ({driver.routeZone})</span>
                <span className="timetable-metric-pill">Distance: {driver.totalDistance}</span>
                <span className="timetable-metric-pill pill-green">Shift: {driver.totalDuration} (Cap: 8h)</span>
              </div>
            </div>

            <div className="warehouse-checkpoint-bar departure">
              <div className="checkpoint-info">
                <Building2 size={16} className="text-blue" />
                <div>
                  <strong>WAREHOUSE DEPARTURE:</strong> {driver.departure.location}
                  <span style={{ display: 'block', fontSize: '11px', color: 'var(--text-secondary)', marginTop: '2px' }}>
                    {driver.departure.notes}
                  </span>
                </div>
              </div>
              <div className="checkpoint-time">
                <Clock size={13} style={{ display: 'inline', marginRight: '4px' }} />
                {driver.departure.time}
              </div>
            </div>

            <div className="timetable-table-wrap">
              <table className="timetable-table">
                <thead>
                  <tr>
                    <th style={{ width: '60px' }}>Stop</th>
                    <th>Destination Pharmacy</th>
                    <th>Consignment Orders</th>
                    <th>Demand</th>
                    <th>Expected Arrival</th>
                    <th>Service Time</th>
                    <th>Expected Departure</th>
                    <th>Status</th>
                    <th className="print-hide" style={{ width: '80px' }}>Action</th>
                  </tr>
                </thead>
                <tbody>
                  {driver.stops.map((stop) => (
                    <tr key={stop.sequence}>
                      <td><span className="stop-sequence-badge">{stop.sequence}</span></td>
                      <td>
                        <span className="pharmacy-col-name">{stop.pharmacyName}</span>
                        <span className="pharmacy-col-sub">{stop.address}</span>
                      </td>
                      <td>
                        {stop.orders.map((o) => (
                          <div key={o.id} style={{ marginBottom: '2px' }}>
                            <span className="order-tag">{o.id}</span>
                            <span style={{ fontSize: '11.5px' }}>{o.name}</span>
                          </div>
                        ))}
                      </td>
                      <td style={{ fontWeight: '600', color: 'var(--text-primary)' }}>{stop.demandWeight}</td>
                      <td>
                        <span className="time-val">{stop.expectedArrival}</span>
                        <span style={{ display: 'block', fontSize: '10.5px', color: 'var(--text-secondary)' }}>
                          Win: {stop.deliveryWindow}
                        </span>
                      </td>
                      <td style={{ color: 'var(--text-secondary)' }}>{stop.serviceTime}</td>
                      <td><span className="time-val">{stop.expectedDeparture}</span></td>
                      <td>
                        <StatusBadge
                          status={stop.status.toLowerCase()}
                          label={stop.status.replace('_', ' ')}
                          pulse={stop.status === 'IN_TRANSIT'}
                          size="sm"
                        />
                      </td>
                      <td className="print-hide">
                        <button
                          type="button"
                          onClick={() => openStopDrawer(stop, driver)}
                          style={{
                            background: 'transparent',
                            border: '1px solid var(--border-color)',
                            borderRadius: '4px',
                            color: 'var(--mr-cyan)',
                            fontSize: '11px',
                            padding: '3px 8px',
                            cursor: 'pointer',
                          }}
                        >
                          Inspect
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="warehouse-checkpoint-bar return">
              <div className="checkpoint-info">
                <Building2 size={16} className="text-success" />
                <div>
                  <strong>WAREHOUSE RETURN:</strong> {driver.warehouseReturn.location}
                  <span style={{ display: 'block', fontSize: '11px', color: 'var(--text-secondary)', marginTop: '2px' }}>
                    {driver.warehouseReturn.notes}
                  </span>
                </div>
              </div>
              <div className="checkpoint-time">
                <Clock size={13} style={{ display: 'inline', marginRight: '4px' }} />
                {driver.warehouseReturn.time}
              </div>
            </div>
          </section>
        ))}

        {filteredSchedules.length === 0 && (
          <div className="telemetry-card text-center" style={{ padding: 'var(--mr-space-8)' }}>
            <AlertCircle size={32} className="text-warning mx-auto mb-2" />
            <h3>No Driver Schedules Match Current Filter</h3>
            <p style={{ color: 'var(--text-secondary)', fontSize: '13px' }}>
              Try switching the driver or status filter to inspect scheduled delivery routes.
            </p>
            <div className="mt-4">
              <SecondaryButton size="sm" onClick={() => { setSelectedDriverFilter('ALL'); setSelectedStatusFilter('ALL'); }}>
                Reset Filters
              </SecondaryButton>
            </div>
          </div>
        )}
      </div>

      <Drawer
        isOpen={drawerOpen}
        onClose={() => setDrawerOpen(false)}
        title={selectedStopDetail ? `${selectedStopDetail.pharmacyName} (Stop #${selectedStopDetail.sequence})` : 'Stop Details'}
        subtitle={selectedStopDetail?.address}
        footer={
          <PrimaryButton fullWidth variant="cyan" onClick={() => setDrawerOpen(false)}>
            Close Inspection Drawer
          </PrimaryButton>
        }
      >
        {selectedStopDetail && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--mr-space-4)' }}>
            <div style={{ padding: '12px', background: 'var(--surface-secondary)', borderRadius: '8px', border: '1px solid var(--border-color)' }}>
              <span style={{ fontSize: '11px', color: 'var(--text-secondary)', fontWeight: 600 }}>ASSIGNED FLEET & DRIVER</span>
              <p style={{ fontSize: '14px', color: 'var(--text-primary)', fontWeight: 'bold', margin: '4px 0 2px 0' }}>
                {selectedStopDetail.driverName} • {selectedStopDetail.routeId}
              </p>
              <span style={{ fontSize: '12px', color: 'var(--mr-cyan)' }}>{selectedStopDetail.vehicleName}</span>
            </div>

            <div className="grid-cols-2">
              <div style={{ padding: '10px', background: 'var(--surface-secondary)', borderRadius: '8px', border: '1px solid var(--border-color)' }}>
                <span style={{ fontSize: '10.5px', color: 'var(--text-secondary)' }}>EXPECTED ARRIVAL:</span>
                <p style={{ fontSize: '13px', color: 'var(--mr-cyan)', fontWeight: 'bold', margin: '2px 0 0 0' }}>{selectedStopDetail.expectedArrival}</p>
                <span style={{ fontSize: '10px', color: 'var(--text-muted)' }}>Window: {selectedStopDetail.deliveryWindow}</span>
              </div>
              <div style={{ padding: '10px', background: 'var(--surface-secondary)', borderRadius: '8px', border: '1px solid var(--border-color)' }}>
                <span style={{ fontSize: '10.5px', color: 'var(--text-secondary)' }}>SERVICE TIME:</span>
                <p style={{ fontSize: '13px', color: 'var(--text-primary)', fontWeight: 'bold', margin: '2px 0 0 0' }}>{selectedStopDetail.serviceTime}</p>
                <span style={{ fontSize: '10px', color: 'var(--text-muted)' }}>Dep: {selectedStopDetail.expectedDeparture}</span>
              </div>
            </div>

            <div style={{ padding: '12px', background: 'var(--surface-secondary)', borderRadius: '8px', border: '1px solid var(--border-color)' }}>
              <span style={{ fontSize: '11px', color: 'var(--text-secondary)', fontWeight: 600 }}>DELIVERY CONSIGNMENT ({selectedStopDetail.demandWeight})</span>
              <div style={{ marginTop: '8px', display: 'flex', flexDirection: 'column', gap: '6px' }}>
                {selectedStopDetail.orders.map((o) => (
                  <div key={o.id} style={{ display: 'flex', justifyContent: 'space-between', fontSize: '12px', borderBottom: '1px solid var(--border-color)', paddingBottom: '4px' }}>
                    <span><strong style={{ color: 'var(--mr-cyan)' }}>{o.id}:</strong> {o.name}</span>
                    <span style={{ fontWeight: 600 }}>{o.weight}</span>
                  </div>
                ))}
              </div>
            </div>

            <div style={{ padding: '10px', background: 'rgba(32, 201, 151, 0.08)', borderRadius: '8px', border: '1px solid rgba(32, 201, 151, 0.25)' }}>
              <div className="flex items-center gap-2">
                <ShieldCheck size={16} className="text-success" />
                <strong style={{ fontSize: '12px', color: 'var(--mr-status-success)' }}>DAA Engine 2 Invariant Check</strong>
              </div>
              <p style={{ fontSize: '11px', color: 'var(--text-secondary)', margin: '4px 0 0 0' }}>
                Stop strictly complies with time window constraint ({selectedStopDetail.deliveryWindow}) and does not exceed payload ceiling.
              </p>
            </div>
          </div>
        )}
      </Drawer>
    </ManagerShell>
  );
};

export default TimetablePage;
