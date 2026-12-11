import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Route as RouteIcon,
  Truck,
  Building2,
  Clock,
  MapPin,
  CheckCircle2,
  Navigation,
  Sparkles,
  Layers,
  ArrowRight,
  Eye,
  Search,
  Filter,
  ShieldCheck,
  RotateCcw,
} from 'lucide-react';
import { Sidebar } from '../components/layout/Sidebar';
import { TopNavigation } from '../components/layout/TopNavigation';
import { PageHeader } from '../components/layout/PageHeader';
import { StatusBadge } from '../components/common/StatusBadge';
import { PrimaryButton, SecondaryButton } from '../components/common/PrimaryButton';
import { Drawer } from '../components/layout/Modal';
import { RouteMap } from '../components/maps/RouteMap';
import { useAuth } from '../context/AuthContext';
import { DEV_WAREHOUSE, DEV_PHARMACIES } from '../fixtures/pharmaciesData';

const ACTIVE_ROUTES_DATA = [
  {
    id: 'RT-HUB-01',
    name: 'Hubballi City Core Route',
    vehicle: 'Cargo Auto (KA-25-EA-1001)',
    vehicleClass: 'Three-Wheeled Cargo Auto (400 kg)',
    driver: 'Rajesh Kumar',
    totalDistanceKm: 18.4,
    totalDurationMin: 68,
    stopsCount: 3,
    status: 'IN_TRANSIT',
    color: '#35C8E8',
    stops: [
      { sequence: 0, location: 'Hubballi Central Warehouse (APMC Amargol)', type: 'ORIGIN', time: '09:00 AM', status: 'DEPARTED' },
      { sequence: 1, location: 'KIMS LifeCare Pharmacy', type: 'PHARMACY', time: '09:35 AM', status: 'DELIVERED', demandKg: 53 },
      { sequence: 2, location: 'Lifeline Medicos', type: 'PHARMACY', time: '10:20 AM', status: 'IN_TRANSIT', demandKg: 60 },
      { sequence: 3, location: 'City Health Pharma', type: 'PHARMACY', time: '11:05 AM', status: 'PENDING', demandKg: 25 },
      { sequence: 4, location: 'Hubballi Central Warehouse (APMC Amargol)', type: 'RETURN', time: '11:55 AM', status: 'PLANNED' },
    ],
  },
  {
    id: 'RT-HUB-02',
    name: 'Vidyanagar Hospital Express',
    vehicle: 'Mini Tempo (KA-25-TB-2002)',
    vehicleClass: 'Four-Wheeled Light Commercial Tempo (1,000 kg)',
    driver: 'Anand Patil',
    totalDistanceKm: 24.2,
    totalDurationMin: 85,
    stopsCount: 2,
    status: 'SCHEDULED',
    color: '#3978F6',
    stops: [
      { sequence: 0, location: 'Hubballi Central Warehouse (APMC Amargol)', type: 'ORIGIN', time: '10:00 AM', status: 'PLANNED' },
      { sequence: 1, location: 'KIMS LifeCare Pharmacy (Batch 2)', type: 'PHARMACY', time: '10:30 AM', status: 'PLANNED', demandKg: 120 },
      { sequence: 2, location: 'Lifeline Medicos', type: 'PHARMACY', time: '11:25 AM', status: 'PLANNED', demandKg: 45 },
      { sequence: 3, location: 'Hubballi Central Warehouse (APMC Amargol)', type: 'RETURN', time: '12:20 PM', status: 'PLANNED' },
    ],
  },
  {
    id: 'RT-DHW-03',
    name: 'Dharwad Twin-City Bulk Corridor',
    vehicle: 'Delivery Truck (KA-25-TC-3003)',
    vehicleClass: 'Medium Delivery Truck (2,500 kg)',
    driver: 'Suresh Shettar',
    totalDistanceKm: 48.6,
    totalDurationMin: 155,
    stopsCount: 2,
    status: 'SCHEDULED',
    color: '#20C997',
    stops: [
      { sequence: 0, location: 'Hubballi Central Warehouse (APMC Amargol)', type: 'ORIGIN', time: '11:30 AM', status: 'PLANNED' },
      { sequence: 1, location: 'Dharwad Central MedStore', type: 'PHARMACY', time: '12:45 PM', status: 'PLANNED', demandKg: 380 },
      { sequence: 2, location: 'Jubilee Circle Pharma', type: 'PHARMACY', time: '02:00 PM', status: 'PLANNED', demandKg: 210 },
      { sequence: 3, location: 'Hubballi Central Warehouse (APMC Amargol)', type: 'RETURN', time: '03:45 PM', status: 'PLANNED' },
    ],
  },
];

import { ManagerShell } from '../components/layout/ManagerShell';
import { useToast } from '../hooks/useToast';

export const RoutesPage = () => {
  const navigate = useNavigate();
  const { toasts, dismissToast } = useToast();

  const [selectedRoute, setSelectedRoute] = useState(ACTIVE_ROUTES_DATA[0]);
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [filterStatus, setFilterStatus] = useState('ALL');

  const filteredRoutes = ACTIVE_ROUTES_DATA.filter((route) => {
    const q = searchQuery.toLowerCase();
    const matchesSearch =
      route.id.toLowerCase().includes(q) ||
      route.name.toLowerCase().includes(q) ||
      route.driver.toLowerCase().includes(q) ||
      route.vehicle.toLowerCase().includes(q) ||
      route.stops.some((s) => s.location.toLowerCase().includes(q));

    return matchesSearch && (filterStatus === 'ALL' || route.status === filterStatus);
  });

  return (
    <ManagerShell
      toasts={toasts}
      onDismissToast={dismissToast}
      onTriggerReplan={() => navigate('/manager/scheduler')}
      onOpenNewOrder={() => navigate('/manager/orders')}
    >
      <PageHeader
        title="Optimised Delivery Routes"
        subtitle="Engine 2 (DAA) OR-Tools VRPTW + Dijkstra shortest-path routes across Hubballi–Dharwad."
        badge={<StatusBadge status="success" label="3 Routes Feasible" pulse />}
        breadcrumbs={[
          { label: 'Command Centre', href: '/manager' },
          { label: 'Routes' },
        ]}
        actions={
          <div className="flex gap-2">
            <SecondaryButton size="md" variant="outline" onClick={() => navigate('/manager/timetable')}>
              View Timetable
            </SecondaryButton>
            <PrimaryButton size="md" variant="cyan" icon={Sparkles} onClick={() => navigate('/manager/scheduler')}>
              Re-plan Routes
            </PrimaryButton>
          </div>
        }
      />

      <div className="telemetry-card mb-6" style={{ padding: 'var(--mr-space-3) var(--mr-space-4)' }}>
        <div className="flex items-center justify-between gap-4 flex-wrap">
          <div className="flex items-center gap-3 flex-1" style={{ minWidth: '240px' }}>
            <Search size={16} className="text-muted" />
            <input
              type="text"
              placeholder="Search routes by ID, driver, vehicle, or stop location..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              style={{
                width: '100%',
                background: 'transparent',
                border: 'none',
                color: 'var(--text-primary)',
                fontSize: '13px',
                outline: 'none',
              }}
            />
          </div>

          <div className="flex items-center gap-2">
            <Filter size={14} className="text-muted" />
            <select
              value={filterStatus}
              onChange={(e) => setFilterStatus(e.target.value)}
              style={{
                background: 'var(--surface-secondary)',
                border: '1px solid var(--border-color)',
                color: 'var(--text-primary)',
                fontSize: '12px',
                padding: '4px 10px',
                borderRadius: 'var(--mr-radius-md)',
                cursor: 'pointer',
                outline: 'none',
              }}
            >
              <option value="ALL">All Statuses</option>
              <option value="IN_TRANSIT">In Transit</option>
              <option value="SCHEDULED">Scheduled</option>
            </select>
            {searchQuery && (
              <button
                type="button"
                onClick={() => setSearchQuery('')}
                style={{
                  background: 'transparent',
                  border: 'none',
                  color: 'var(--mr-cyan)',
                  fontSize: '11px',
                  cursor: 'pointer',
                }}
              >
                Clear
              </button>
            )}
          </div>
        </div>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '1.2fr 1fr', gap: 'var(--mr-space-6)', marginBottom: 'var(--mr-space-6)' }}>
        <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--mr-space-4)' }}>
          {filteredRoutes.map((route) => {
            const isSelected = selectedRoute?.id === route.id;
            return (
              <motion.div
                key={route.id}
                layout
                whileHover={{ y: -2 }}
                onClick={() => setSelectedRoute(route)}
                className="telemetry-card"
                style={{
                  padding: 'var(--mr-space-5)',
                  cursor: 'pointer',
                  borderLeft: `4px solid ${route.color}`,
                  borderColor: isSelected ? route.color : 'var(--border-color)',
                  boxShadow: isSelected ? `0 0 16px ${route.color}25` : undefined,
                }}
              >
                <div className="flex items-center justify-between mb-2">
                  <div className="flex items-center gap-2">
                    <span
                      style={{
                        fontFamily: 'var(--mr-font-mono)',
                        fontSize: '11px',
                        fontWeight: 'bold',
                        color: route.color,
                        background: `${route.color}18`,
                        padding: '2px 8px',
                        borderRadius: '4px',
                        border: `1px solid ${route.color}40`,
                      }}
                    >
                      {route.id}
                    </span>
                    <h3 style={{ fontSize: '15px', color: 'var(--text-primary)', fontWeight: 'bold', margin: 0 }}>
                      {route.name}
                    </h3>
                  </div>
                  <StatusBadge
                    status={route.status === 'IN_TRANSIT' ? 'in_transit' : 'info'}
                    label={route.status.replace('_', ' ')}
                    pulse={route.status === 'IN_TRANSIT'}
                    size="sm"
                  />
                </div>

                <div style={{ display: 'flex', alignItems: 'center', gap: '16px', fontSize: '12px', color: 'var(--text-secondary)', marginBottom: '12px' }}>
                  <span>Vehicle: <strong style={{ color: 'var(--text-primary)' }}>{route.vehicle}</strong></span>
                  <span>Driver: <strong style={{ color: 'var(--text-primary)' }}>{route.driver}</strong></span>
                </div>

                <div style={{ background: 'var(--surface-secondary)', border: '1px solid var(--border-color)', borderRadius: '8px', padding: '10px 12px' }}>
                  <span style={{ fontSize: '10px', color: 'var(--text-secondary)', fontWeight: 'bold', display: 'block', marginBottom: '8px', letterSpacing: '0.06em' }}>
                    ORDERED STOP SEQUENCE (START & RETURN TO WAREHOUSE):
                  </span>
                  <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
                    {route.stops.map((st, i) => {
                      const isEndpoint = st.type === 'ORIGIN' || st.type === 'RETURN';
                      return (
                        <div key={i} style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', fontSize: '11.5px' }}>
                          <div className="flex items-center gap-2">
                            <span
                              style={{
                                display: 'inline-flex',
                                alignItems: 'center',
                                justifyContent: 'center',
                                width: '18px',
                                height: '18px',
                                borderRadius: '50%',
                                fontSize: '10px',
                                fontWeight: 700,
                                background: isEndpoint ? 'rgba(57, 120, 246, 0.2)' : 'rgba(53, 200, 232, 0.15)',
                                color: isEndpoint ? 'var(--mr-electric-blue)' : 'var(--mr-cyan)',
                              }}
                            >
                              {st.sequence}
                            </span>
                            <span style={{ color: isEndpoint ? 'var(--mr-cyan)' : 'var(--text-primary)', fontWeight: isEndpoint ? 600 : 400 }}>
                              {st.location}
                            </span>
                          </div>
                          <div className="flex items-center gap-2">
                            {st.demandKg && <span style={{ fontSize: '10.5px', color: 'var(--text-secondary)' }}>{st.demandKg} kg</span>}
                            <span style={{ color: 'var(--text-secondary)', fontFamily: 'var(--mr-font-mono)' }}>{st.time}</span>
                          </div>
                        </div>
                      );
                    })}
                  </div>
                </div>

                <div className="flex items-center justify-between mt-3 pt-2" style={{ borderTop: '1px solid var(--border-color)' }}>
                  <span style={{ fontSize: '11px', color: 'var(--text-secondary)' }}>
                    Distance: <strong>{route.totalDistanceKm} km</strong> • Duration: <strong>{route.totalDurationMin} mins</strong>
                  </span>
                  <SecondaryButton
                    size="sm"
                    variant="ghost"
                    onClick={(e) => {
                      e.stopPropagation();
                      setSelectedRoute(route);
                      setDrawerOpen(true);
                    }}
                  >
                    Inspect Route →
                  </SecondaryButton>
                </div>
              </motion.div>
            );
          })}

          {filteredRoutes.length === 0 && (
            <div className="telemetry-card text-center" style={{ padding: 'var(--mr-space-8)' }}>
              <RouteIcon size={32} className="text-muted mx-auto mb-2" />
              <h3>No Routes Match "{searchQuery}"</h3>
              <p style={{ color: 'var(--text-secondary)', fontSize: '13px' }}>
                Try searching by route code, pharmacy name, driver name, or reset your filters.
              </p>
              <div className="mt-4">
                <SecondaryButton size="sm" onClick={() => { setSearchQuery(''); setFilterStatus('ALL'); }}>
                  Reset Filters
                </SecondaryButton>
              </div>
            </div>
          )}
        </div>

        <div className="telemetry-card" style={{ padding: 'var(--mr-space-4)', position: 'sticky', top: '84px', height: 'fit-content' }}>
          <div className="flex items-center justify-between mb-3">
            <div>
              <h4 style={{ fontSize: '14px', fontWeight: 'bold', color: 'var(--text-primary)' }}>
                {selectedRoute ? `Route Vector: ${selectedRoute.id}` : 'Twin-City Road Map'}
              </h4>
              <span style={{ fontSize: '11px', color: 'var(--text-secondary)' }}>
                {selectedRoute ? `${selectedRoute.name} (${selectedRoute.driver})` : 'All routes rendered'}
              </span>
            </div>
            <StatusBadge status="info" label="Dijkstra + OSM" size="sm" />
          </div>

          <div style={{ height: '380px', borderRadius: 'var(--mr-radius-md)', overflow: 'hidden' }}>
            <RouteMap height="100%" activeRouteId={selectedRoute ? selectedRoute.id : 'ALL'} showStopPanel={false} />
          </div>

          {selectedRoute && (
            <div style={{ marginTop: '12px', padding: '12px', background: 'var(--surface-secondary)', borderRadius: '8px', border: '1px solid var(--border-color)' }}>
              <div className="flex items-center justify-between mb-1">
                <strong style={{ fontSize: '12.5px', color: 'var(--text-primary)' }}>{selectedRoute.name}</strong>
                <span style={{ fontSize: '11px', color: selectedRoute.color, fontWeight: 700 }}>{selectedRoute.totalDistanceKm} km</span>
              </div>
              <p style={{ fontSize: '11.5px', color: 'var(--text-secondary)', margin: '0 0 6px 0' }}>
                Vehicle: {selectedRoute.vehicle} • Total Stops: {selectedRoute.stopsCount} Pharmacies.
              </p>
              <div className="flex items-center gap-1.5" style={{ fontSize: '10.5px', color: 'var(--mr-status-success)' }}>
                <ShieldCheck size={13} />
                <span>Origin & Return to APMC Amargol Central Warehouse Guaranteed.</span>
              </div>
            </div>
          )}
        </div>
      </div>

      <Drawer
        isOpen={drawerOpen}
        onClose={() => setDrawerOpen(false)}
        title={selectedRoute ? `Route ${selectedRoute.id}` : 'Route Details'}
        subtitle={selectedRoute?.name}
        footer={
          <PrimaryButton fullWidth variant="cyan" onClick={() => setDrawerOpen(false)}>
            Close Inspection Drawer
          </PrimaryButton>
        }
      >
        {selectedRoute && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--mr-space-4)' }}>
            <div className="flex items-center justify-between">
              <span style={{ fontSize: '12px', color: 'var(--text-secondary)' }}>STATUS:</span>
              <StatusBadge status={selectedRoute.status === 'IN_TRANSIT' ? 'in_transit' : 'info'} label={selectedRoute.status.replace('_', ' ')} />
            </div>

            <div style={{ padding: '12px', background: 'var(--surface-secondary)', borderRadius: '8px', border: '1px solid var(--border-color)' }}>
              <span style={{ fontSize: '11px', color: 'var(--text-secondary)', fontWeight: 600 }}>ASSIGNED VEHICLE & DRIVER:</span>
              <p style={{ fontSize: '13px', color: 'var(--text-primary)', fontWeight: 'bold', margin: '4px 0 2px 0' }}>{selectedRoute.vehicle}</p>
              <span style={{ fontSize: '12px', color: 'var(--mr-cyan)' }}>Driver: {selectedRoute.driver}</span>
            </div>

            <div style={{ padding: '12px', background: 'var(--surface-secondary)', borderRadius: '8px', border: '1px solid var(--border-color)' }}>
              <span style={{ fontSize: '11px', color: 'var(--mr-cyan)', fontWeight: 'bold', display: 'block', marginBottom: '8px' }}>
                STOP SEQUENCE & EXPECTED TIMINGS:
              </span>
              {selectedRoute.stops.map((st) => (
                <div key={st.sequence} style={{ padding: '8px 0', borderBottom: '1px solid var(--border-color)', display: 'flex', justifyContent: 'space-between', fontSize: '12px' }}>
                  <div>
                    <strong style={{ color: 'var(--text-primary)' }}>Stop {st.sequence}: {st.location}</strong>
                    {st.demandKg && <span style={{ fontSize: '10.5px', color: 'var(--text-secondary)', display: 'block' }}>Demand: {st.demandKg} kg</span>}
                  </div>
                  <span style={{ color: 'var(--text-secondary)', fontFamily: 'var(--mr-font-mono)' }}>{st.time}</span>
                </div>
              ))}
            </div>
          </div>
        )}
      </Drawer>
    </ManagerShell>
  );
};

export default RoutesPage;
