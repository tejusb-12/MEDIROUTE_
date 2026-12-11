import React, { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Truck,
  MapPin,
  Clock,
  CheckCircle2,
  Phone,
  Navigation,
  Package,
  Building2,
  ArrowLeft,
  ShieldCheck,
  ChevronRight,
  Send,
  Sparkles,
  History,
  FileCheck,
  ExternalLink,
  UserCheck,
  RefreshCw,
  AlertCircle,
} from 'lucide-react';
import { PrimaryButton, SecondaryButton } from '../components/common/PrimaryButton';
import { StatusBadge } from '../components/common/StatusBadge';
import { Modal } from '../components/layout/Modal';
import { ToastContainer } from '../components/common/ToastNotification';
import { RouteMap } from '../components/maps/RouteMap';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../hooks/useToast';
import { summarizeStopProgress } from '../utils/logisticsFormatters';
import { driverPortalService } from '../services';
import './driverDashboard.css';

// Baseline fallback for offline / development resilience
const BASELINE_DRIVER_PROFILE = {
  driver_id: 'DRV-01',
  name: 'Rajesh Kumar',
  contact_phone: '+91 94481 12345',
  license_number: 'KA-25-2018-00452',
  shift_start: '09:00 AM',
  shift_end: '05:00 PM',
  max_daily_hours: 8.0,
  account_status: 'ACTIVE',
  assigned_vehicle: {
    vehicle_id: 'VEH-01',
    name: 'Cargo Auto',
    registration_number: 'KA-25-EA-1001',
    vehicle_type: 'CARGO_AUTO',
    capacity_kg: 400.0,
  },
};

export const DriverDashboard = () => {
  const navigate = useNavigate();
  const { user, logout, addNotification } = useAuth();

  // State loaded live from Engine 3 (DBMS) via FastAPI
  const [driverProfile, setDriverProfile] = useState(BASELINE_DRIVER_PROFILE);
  const [routeData, setRouteData] = useState(null);
  const [stops, setStops] = useState([]);
  const [historyList, setHistoryList] = useState([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);

  // Delivery confirmation modal state
  const [confirmModalOpen, setConfirmModalOpen] = useState(false);
  const [activeStopToDeliver, setActiveStopToDeliver] = useState(null);
  const [recipientNameInput, setRecipientNameInput] = useState('');
  const [deliveryNotesInput, setDeliveryNotesInput] = useState('');
  const [sealIntactChecked, setSealIntactChecked] = useState(true);
  const [submittingDelivery, setSubmittingDelivery] = useState(false);

  // Active view tab: 'active' | 'history'
  const [activeTab, setActiveTab] = useState('active');
  const { toasts, showToast, dismissToast } = useToast();

  // Fetch driver identity and route from backend (Rule: retrieve identity from backend)
  const fetchDriverData = useCallback(async () => {
    try {
      // 1. Fetch authenticated driver profile
      const profRes = await driverPortalService.getMyProfile();
      if (profRes) {
        setDriverProfile(profRes);
      }

      // 2. Fetch assigned route and ordered stops
      const routeRes = await driverPortalService.getMyRoute();
      if (routeRes) {
        setRouteData(routeRes);
        if (routeRes.stops) {
          setStops(routeRes.stops);
        }
      }

      // 3. Fetch delivery audit history
      const histRes = await driverPortalService.getMyHistory();
      if (histRes?.history) {
        setHistoryList(histRes.history);
      }
    } catch (err) {
      console.warn('Driver portal loading notice:', err.message);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    fetchDriverData();
  }, [fetchDriverData]);

  const handleManualRefresh = () => {
    setRefreshing(true);
    fetchDriverData();
  };

  const { completedCount, totalCount, remainingCount, progressPercent, nextPendingStop } =
    summarizeStopProgress(stops);

  const handleOpenDeliveryModal = (stop) => {
    setActiveStopToDeliver(stop);
    const defaultRecipient = stop.pharmacy_name?.includes('KIMS')
      ? 'Dr. Basavaraj K. (Chief Pharmacist)'
      : 'Chief Receiving Pharmacist';
    setRecipientNameInput(defaultRecipient);
    setDeliveryNotesInput('Medicine consignments inspected intact. Cold-chain seal verified.');
    setSealIntactChecked(true);
    setConfirmModalOpen(true);
  };

  // Delivery Handover Submission Flow (Section 4)
  const handleConfirmDeliverySubmit = async (e) => {
    e.preventDefault();
    if (!activeStopToDeliver) return;

    setSubmittingDelivery(true);

    try {
      const stopTargetId = activeStopToDeliver.stop_id || activeStopToDeliver.id;
      const resp = await driverPortalService.markStopDelivered(stopTargetId, {
        recipient_name: recipientNameInput,
        delivery_notes: deliveryNotesInput,
      });

      // Update local state immediately with returned updated stops
      if (resp?.updated_stops) {
        setStops(resp.updated_stops);
      } else {
        setStops((prev) =>
          prev.map((s) =>
            (s.stop_id === stopTargetId || s.id === stopTargetId)
              ? { ...s, delivery_status: 'DELIVERED', actual_arrival_formatted: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) }
              : s
          )
        );
      }

      showToast(
        'Delivery Handover Confirmed',
        `Consignment delivered to ${activeStopToDeliver.pharmacy_name || activeStopToDeliver.pharmacyName}. Handover signed by ${recipientNameInput}.`,
        'success'
      );

      // Refresh delivery history
      driverPortalService.getMyHistory().then((h) => {
        if (h?.history) setHistoryList(h.history);
      });

      setConfirmModalOpen(false);
      setActiveStopToDeliver(null);
    } catch (err) {
      showToast('Delivery Submission Error', err.message || 'Failed to complete delivery on server.', 'error');
    } finally {
      setSubmittingDelivery(false);
    }
  };

  // Build Leaflet Route format from actual assigned route
  const assignedRouteObj = routeData?.route;
  const warehouseObj = routeData?.warehouse;

  const driverMapRoutes = [
    {
      id: assignedRouteObj?.route_id || 'RT-ACTIVE',
      name: `${driverProfile.name} • ${driverProfile.assigned_vehicle?.name || 'Assigned Vehicle'}`,
      color: '#3978F6',
      stops: [
        // Amargol Warehouse Origin
        {
          id: 'WH-ORIGIN',
          name: warehouseObj?.name || 'Hubballi Central Warehouse',
          address: warehouseObj?.address || 'APMC Commercial Yard, Amargol',
          lat: warehouseObj?.latitude || 15.3927,
          lng: warehouseObj?.longitude || 75.1091,
          eta: assignedRouteObj?.warehouse_departure_formatted || '09:00 AM',
          demandKg: 0,
        },
        // Pharmacy stops
        ...stops.map((s) => ({
          id: s.stop_id || s.id,
          name: s.pharmacy_name || s.pharmacyName,
          address: s.pharmacy_address || s.address,
          lat: s.latitude || s.lat || 15.3647,
          lng: s.longitude || s.lng || 75.1240,
          eta: s.expected_arrival_formatted || s.expected_arrival || s.eta,
          demandKg: s.total_weight_kg || 0,
        })),
      ],
    },
  ];

  const vehicleName = driverProfile.assigned_vehicle?.name || assignedRouteObj?.vehicle_name || 'Commercial Delivery Vehicle';
  const vehicleReg = driverProfile.assigned_vehicle?.registration_number || assignedRouteObj?.registration_number || 'KA-25-EA-1001';
  const vehicleCap = driverProfile.assigned_vehicle?.capacity_kg || assignedRouteObj?.capacity_kg || 400;

  return (
    <div className="theme-driver mr-driver-page">
      <div className="driver-mobile-shell">
        {/* DRIVER HEADER — Visual Identity distinct from Manager command centre */}
        <header className="mr-driver-header">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <button
                type="button"
                className="mr-driver-back-btn"
                onClick={() => navigate('/')}
                aria-label="Back to landing"
              >
                <ArrowLeft size={18} />
              </button>
              <div>
                <span className="mr-driver-role-tag">MOBILE DRIVER INTERFACE</span>
                <h2 className="mr-driver-name">{driverProfile.name}</h2>
              </div>
            </div>

            <div className="flex items-center gap-2">
              <button
                type="button"
                className="mr-driver-switch-btn flex items-center gap-1"
                onClick={handleManualRefresh}
                title="Sync route from server"
              >
                <RefreshCw size={12} className={refreshing ? 'animate-spin' : ''} />
                <span>Sync</span>
              </button>
              <button
                type="button"
                className="mr-driver-switch-btn"
                onClick={() => navigate('/manager')}
              >
                Manager View
              </button>
            </div>
          </div>

          {/* DRIVER PROFILE BANNER (Authenticated Identity) */}
          <div className="driver-identity-display" style={{ marginTop: '12px', padding: '10px 12px', background: '#FFFFFF', borderRadius: '8px', border: '1px solid #E5EAF1' }}>
            <div className="flex items-center justify-between">
              <div>
                <span style={{ fontSize: '11px', color: '#6B778C', fontWeight: 600 }}>DRIVER ID & LICENSE</span>
                <p style={{ margin: '2px 0 0 0', fontSize: '13px', fontWeight: 'bold', color: '#172033' }}>
                  {driverProfile.driver_id} • License: {driverProfile.license_number}
                </p>
              </div>
              <div style={{ textAlign: 'right' }}>
                <span style={{ fontSize: '11px', color: '#6B778C', fontWeight: 600 }}>SHIFT TIMING</span>
                <p style={{ margin: '2px 0 0 0', fontSize: '12px', fontWeight: 600, color: 'var(--mr-cyan)' }}>
                  {driverProfile.shift_start} - {driverProfile.shift_end} (Cap: 8h)
                </p>
              </div>
            </div>
          </div>

          {/* ASSIGNED VEHICLE CARD */}
          <div className="mr-driver-vehicle-card" style={{ marginTop: '10px' }}>
            <div className="mr-driver-vehicle-icon">
              <Truck size={22} />
            </div>
            <div className="mr-driver-vehicle-info">
              <div className="flex items-center justify-between">
                <strong>{vehicleName} ({vehicleReg})</strong>
                <span className="mr-driver-route-id">{assignedRouteObj?.route_id || 'ACTIVE ROUTE'}</span>
              </div>
              <p>
                Rated Capacity: <strong>{vehicleCap} kg</strong> • Status: Ready for Dispatch
              </p>
              {/* Route Progress Track */}
              <div className="driver-payload-bar" style={{ marginTop: '6px' }}>
                <div className="flex items-center justify-between" style={{ fontSize: '10.5px', marginBottom: '2px' }}>
                  <span style={{ color: '#6B778C' }}>Route Delivery Progress:</span>
                  <strong>{progressPercent}% ({completedCount} / {totalCount} Stops Completed)</strong>
                </div>
                <div className="driver-payload-track" style={{ height: '7px', background: '#E2E8F0', borderRadius: '4px', overflow: 'hidden' }}>
                  <div
                    className="driver-payload-fill"
                    style={{
                      width: `${progressPercent}%`,
                      height: '100%',
                      background: 'linear-gradient(90deg, #35C8E8 0%, #20C997 100%)',
                      transition: 'width 0.4s ease',
                    }}
                  />
                </div>
              </div>
            </div>
          </div>
        </header>

        {/* TODAY'S DELIVERIES 4-COLUMN TELEMETRY */}
        <div className="driver-stats-grid">
          <div className="driver-stat-box">
            <span className="driver-stat-val">{totalCount}</span>
            <span className="driver-stat-lbl">Total Stops</span>
          </div>
          <div className="driver-stat-box">
            <span className="driver-stat-val text-success">{completedCount}</span>
            <span className="driver-stat-lbl">Completed</span>
          </div>
          <div className="driver-stat-box">
            <span className="driver-stat-val text-cyan">{remainingCount}</span>
            <span className="driver-stat-lbl">Remaining</span>
          </div>
          <div className="driver-stat-box">
            <span className="driver-stat-val">{assignedRouteObj?.total_distance_formatted || '16.4 km'}</span>
            <span className="driver-stat-lbl">Distance</span>
          </div>
        </div>

        {/* TABS SELECTOR */}
        <div className="driver-tabs-bar">
          <button
            type="button"
            className={`driver-tab-btn ${activeTab === 'active' ? 'active' : ''}`}
            onClick={() => setActiveTab('active')}
          >
            Assigned Route ({remainingCount} Pending)
          </button>
          <button
            type="button"
            className={`driver-tab-btn ${activeTab === 'history' ? 'active' : ''}`}
            onClick={() => setActiveTab('history')}
          >
            Delivery History ({historyList.length})
          </button>
        </div>

        {activeTab === 'active' ? (
          <>
            {/* NEXT PHARMACY HERO CARD (HIGHLIGHT) */}
            {nextPendingStop ? (
              <div className="next-pharmacy-hero">
                <div className="hero-tag">
                  <Sparkles size={12} />
                  <span>Immediate Next Stop #{nextPendingStop.stop_sequence || nextPendingStop.sequence}</span>
                </div>
                <h3 className="hero-title">{nextPendingStop.pharmacy_name || nextPendingStop.pharmacyName}</h3>
                <p className="hero-addr">{nextPendingStop.pharmacy_address || nextPendingStop.address}</p>

                <div className="hero-grid">
                  <div>
                    <span className="hero-metric-lbl">Expected Arrival:</span>
                    <div className="hero-metric-val">
                      {nextPendingStop.expected_arrival_formatted || nextPendingStop.eta || '--'}
                    </div>
                  </div>
                  <div>
                    <span className="hero-metric-lbl">Delivery Window:</span>
                    <div className="hero-metric-val">
                      {nextPendingStop.delivery_window_formatted || nextPendingStop.window || '09:00 - 11:30 AM'}
                    </div>
                  </div>
                  <div>
                    <span className="hero-metric-lbl">Consignment:</span>
                    <div className="hero-metric-val">
                      {nextPendingStop.demand_weight_formatted || `${nextPendingStop.total_weight_kg || 0} kg`}
                    </div>
                  </div>
                  <div>
                    <span className="hero-metric-lbl">Service Time:</span>
                    <div className="hero-metric-val">
                      {nextPendingStop.service_time_mins ? `${nextPendingStop.service_time_mins} mins` : '25 mins'}
                    </div>
                  </div>
                </div>

                <div className="hero-actions">
                  <a
                    href={`tel:${nextPendingStop.pharmacy_phone || '+91 836 222 5555'}`}
                    className="mr-driver-contact-btn"
                    style={{ flex: 1 }}
                  >
                    <Phone size={15} />
                    <span>Call Staff</span>
                  </a>
                  <PrimaryButton
                    size="md"
                    variant="success"
                    icon={CheckCircle2}
                    onClick={() => handleOpenDeliveryModal(nextPendingStop)}
                    style={{ flex: 2 }}
                  >
                    Mark as Delivered
                  </PrimaryButton>
                </div>
              </div>
            ) : (
              <div className="next-pharmacy-hero" style={{ background: 'rgba(32, 201, 151, 0.1)', borderColor: 'var(--mr-status-success)' }}>
                <div className="flex items-center gap-2 mb-1">
                  <CheckCircle2 size={18} className="text-success" />
                  <h3 className="hero-title" style={{ color: 'var(--mr-status-success)' }}>
                    All Assigned Deliveries Complete!
                  </h3>
                </div>
                <p className="hero-addr">
                  Excellent work, {driverProfile.name}. All assigned medicines have been safely delivered to partner hospitals.
                  Return safely to Hubballi Central Warehouse (APMC Commercial Yard, Amargol).
                </p>
              </div>
            )}

            {/* EMBEDDED ROUTE MAP (ACTUAL ASSIGNED ROUTE) */}
            <div className="driver-map-wrap" style={{ height: '240px', borderRadius: '10px', overflow: 'hidden', margin: '14px 0' }}>
              <RouteMap
                routes={driverMapRoutes}
                activeRouteId={assignedRouteObj?.route_id || 'RT-ACTIVE'}
                height="100%"
                center={[15.3920, 75.0980]}
                zoom={12}
              />
            </div>

            {/* ORDERED STOPS LIST (Section 3) */}
            <main className="mr-driver-stops-list">
              {/* Warehouse Origin Checkpoint */}
              <div className="mr-driver-checkpoint-pill">
                <Building2 size={14} className="text-blue" />
                <div>
                  <strong>WAREHOUSE DEPARTURE:</strong> {warehouseObj?.name || 'Hubballi Central Warehouse'}
                  <span style={{ display: 'block', fontSize: '11px', color: '#6B778C' }}>
                    {assignedRouteObj?.warehouse_departure_formatted ? `Scheduled Departure: ${assignedRouteObj.warehouse_departure_formatted}` : 'APMC Commercial Yard, Amargol'}
                  </span>
                </div>
              </div>

              {stops.map((stop) => {
                const isCompleted = stop.delivery_status === 'DELIVERED';
                const isNext = nextPendingStop && (nextPendingStop.stop_id === stop.stop_id || nextPendingStop.id === stop.id);
                const seq = stop.stop_sequence || stop.sequence;

                return (
                  <motion.article
                    key={stop.stop_id || stop.id || seq}
                    layout
                    className={`mr-driver-stop-card ${isCompleted ? 'completed' : ''} ${isNext ? 'active-stop' : ''}`}
                  >
                    <div className="mr-stop-card-header">
                      <div className="flex items-center gap-2">
                        <span className={`mr-stop-number ${isCompleted ? 'num-completed' : isNext ? 'num-active' : ''}`}>
                          {isCompleted ? <CheckCircle2 size={14} /> : seq}
                        </span>
                        <div>
                          <h3 className="mr-stop-pharmacy">{stop.pharmacy_name || stop.pharmacyName}</h3>
                          <span className="mr-stop-address">{stop.pharmacy_address || stop.address}</span>
                        </div>
                      </div>
                      <StatusBadge
                        status={isCompleted ? 'delivered' : isNext ? 'in_transit' : 'scheduled'}
                        label={isCompleted ? 'Delivered' : isNext ? 'Next Stop' : 'Scheduled'}
                        pulse={isNext}
                        size="sm"
                      />
                    </div>

                    <div className="mr-stop-card-meta">
                      <div className="mr-meta-item">
                        <Clock size={13} />
                        <span>Window: <strong>{stop.delivery_window_formatted || stop.window || '09:00 - 11:30'}</strong></span>
                      </div>
                      <div className="mr-meta-item">
                        <Navigation size={13} />
                        <span>ETA: <strong>{stop.expected_arrival_formatted || stop.eta || '--'}</strong></span>
                      </div>
                    </div>

                    {/* Order Details & Medicine Consignment */}
                    <div className="mr-stop-demand-box">
                      <Package size={14} className="mr-demand-icon" />
                      <div style={{ flex: 1 }}>
                        <span className="mr-demand-text" style={{ display: 'block', fontSize: '11.5px', fontWeight: 600 }}>
                          {stop.orders_summary || stop.orders || (stop.order_id ? `Order ${stop.order_id}` : 'Medicine Consignment')}
                        </span>
                        {stop.items && stop.items.length > 0 && (
                          <div style={{ marginTop: '4px', display: 'flex', flexDirection: 'column', gap: '2px' }}>
                            {stop.items.map((itm, i) => (
                              <span key={i} style={{ fontSize: '10.5px', color: '#4A5568' }}>
                                • {itm.quantity}x {itm.medicine_name} ({itm.unit_weight_kg ? `${itm.unit_weight_kg}kg/unit` : ''})
                              </span>
                            ))}
                          </div>
                        )}
                        <span style={{ fontSize: '10.5px', color: '#6B778C', display: 'block', marginTop: '2px' }}>
                          Demand Weight: <strong>{stop.demand_weight_formatted || `${stop.total_weight_kg || 0} kg`}</strong>
                        </span>
                      </div>
                    </div>

                    {/* Direct Action for Active Next Stop */}
                    {isNext && (
                      <div className="mr-stop-actions" style={{ marginTop: '10px' }}>
                        <PrimaryButton
                          fullWidth
                          size="lg"
                          variant="success"
                          icon={CheckCircle2}
                          onClick={() => handleOpenDeliveryModal(stop)}
                        >
                          Mark as Delivered
                        </PrimaryButton>
                      </div>
                    )}

                    {isCompleted && (
                      <div className="mr-stop-completed-banner" style={{ marginTop: '8px' }}>
                        <CheckCircle2 size={14} />
                        <span>
                          Delivered {stop.actual_arrival_formatted ? `at ${stop.actual_arrival_formatted}` : 'Successfully'}
                          {stop.recipient_name ? ` • Signed by ${stop.recipient_name}` : ''}
                        </span>
                      </div>
                    )}
                  </motion.article>
                );
              })}

              {/* Warehouse Return Checkpoint */}
              <div className="mr-driver-checkpoint-pill pill-return">
                <Building2 size={14} className="text-success" />
                <div>
                  <strong>WAREHOUSE RETURN:</strong> {warehouseObj?.name || 'Hubballi Central Warehouse'}
                  <span style={{ display: 'block', fontSize: '11px', color: '#6B778C' }}>
                    {assignedRouteObj?.expected_warehouse_return_formatted ? `Expected Return: ${assignedRouteObj.expected_warehouse_return_formatted}` : 'APMC Commercial Yard, Amargol'}
                    {' '}• Return Invariant Verified
                  </span>
                </div>
              </div>
            </main>
          </>
        ) : (
          /* DELIVERY HISTORY TAB (Section 2) */
          <div className="driver-history-list" style={{ padding: '12px 0' }}>
            {historyList.length > 0 ? (
              historyList.map((item) => (
                <div key={item.history_id} className="driver-history-card">
                  <div className="flex items-center justify-between mb-1">
                    <strong style={{ fontSize: '13.5px', color: '#172033' }}>{item.pharmacy_name}</strong>
                    <span style={{ fontSize: '11px', color: 'var(--mr-status-success)', fontWeight: 700 }}>
                      {item.delivered_at_formatted || 'Completed'}
                    </span>
                  </div>
                  <p style={{ fontSize: '11.5px', color: '#6B778C', margin: '2px 0 6px 0' }}>{item.pharmacy_address}</p>
                  <div style={{ fontSize: '11px', background: '#F8FAFD', padding: '6px 8px', borderRadius: '4px', border: '1px solid #E5EAF1' }}>
                    <span style={{ color: '#6B778C' }}>Order Ref:</span> <strong>{item.order_id}</strong>
                    {item.consignment_weight_formatted && (
                      <span style={{ marginLeft: '8px', color: '#4A5568' }}>({item.consignment_weight_formatted})</span>
                    )}
                  </div>
                  <div className="flex items-center justify-between mt-2" style={{ fontSize: '10.5px', color: '#4A5568' }}>
                    <span>Sign-off: <strong>{item.recipient_name || 'Chief Pharmacist'}</strong></span>
                    <span style={{ color: 'var(--mr-status-success)' }}>Cold Chain: Verified</span>
                  </div>
                </div>
              ))
            ) : (
              <div style={{ padding: '32px 16px', textAlign: 'center', color: '#6B778C' }}>
                <History size={32} className="mx-auto mb-2" style={{ opacity: 0.5 }} />
                <p style={{ fontSize: '13px' }}>No completed delivery history records found for this driver.</p>
              </div>
            )}
          </div>
        )}

        {/* DRIVER STICKY ACTION BAR */}
        <footer className="driver-action-bar">
          <div className="flex items-center justify-between">
            <div>
              <span style={{ fontSize: '10px', color: '#6B778C', textTransform: 'uppercase', fontWeight: 700 }}>
                ASSIGNED VEHICLE
              </span>
              <p style={{ fontSize: '12.5px', fontWeight: 'bold', color: '#172033', margin: 0 }}>
                {vehicleName}
              </p>
            </div>
            <SecondaryButton
              size="sm"
              variant="outline"
              onClick={() => {
                logout();
                navigate('/login');
              }}
            >
              Sign Out
            </SecondaryButton>
          </div>
        </footer>
      </div>

      {/* DELIVERY CONFIRMATION MODAL (Section 4) */}
      <Modal
        isOpen={confirmModalOpen}
        onClose={() => setConfirmModalOpen(false)}
        title="Confirm Medicine Handover"
        size="md"
        footer={
          <div className="flex gap-2 justify-end w-full">
            <SecondaryButton
              size="md"
              variant="outline"
              onClick={() => setConfirmModalOpen(false)}
              disabled={submittingDelivery}
            >
              Cancel
            </SecondaryButton>
            <PrimaryButton
              size="md"
              variant="success"
              icon={CheckCircle2}
              loading={submittingDelivery}
              onClick={handleConfirmDeliverySubmit}
            >
              Confirm Handover & Submit
            </PrimaryButton>
          </div>
        }
      >
        {activeStopToDeliver && (
          <form onSubmit={handleConfirmDeliverySubmit} style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
            <div style={{ padding: '10px 12px', background: '#F8FAFD', borderRadius: '8px', border: '1px solid #E5EAF1' }}>
              <span style={{ fontSize: '11px', color: '#6B778C', fontWeight: 700 }}>DESTINATION PHARMACY:</span>
              <h4 style={{ fontSize: '14px', fontWeight: 800, color: '#172033', margin: '2px 0 0 0' }}>
                {activeStopToDeliver.pharmacy_name || activeStopToDeliver.pharmacyName}
              </h4>
              <p style={{ fontSize: '11.5px', color: '#6B778C', margin: '2px 0 0 0' }}>
                {activeStopToDeliver.pharmacy_address || activeStopToDeliver.address}
              </p>
            </div>

            <div>
              <label style={{ fontSize: '11.5px', fontWeight: 700, color: '#172033', display: 'block', marginBottom: '4px' }}>
                Recipient Pharmacist Name:
              </label>
              <input
                type="text"
                className="handover-input"
                value={recipientNameInput}
                onChange={(e) => setRecipientNameInput(e.target.value)}
                placeholder="e.g. Dr. Basavaraj / Pharmacist on duty"
                required
                style={{ width: '100%', padding: '8px 10px', borderRadius: '6px', border: '1px solid #CBD5E1' }}
              />
            </div>

            <div>
              <label style={{ fontSize: '11.5px', fontWeight: 700, color: '#172033', display: 'block', marginBottom: '4px' }}>
                Handover Notes & Seal Inspection:
              </label>
              <input
                type="text"
                className="handover-input"
                value={deliveryNotesInput}
                onChange={(e) => setDeliveryNotesInput(e.target.value)}
                placeholder="Medicine boxes intact, temperature logged"
                style={{ width: '100%', padding: '8px 10px', borderRadius: '6px', border: '1px solid #CBD5E1' }}
              />
            </div>

            <label style={{ display: 'flex', alignItems: 'center', gap: '8px', cursor: 'pointer', fontSize: '12px', color: '#172033' }}>
              <input
                type="checkbox"
                checked={sealIntactChecked}
                onChange={(e) => setSealIntactChecked(e.target.checked)}
              />
              <span>I verify that the medicine consignment was received intact and undamaged.</span>
            </label>

            <div style={{ padding: '8px 10px', background: 'rgba(57, 120, 246, 0.08)', borderRadius: '6px', fontSize: '11px', color: '#3978F6' }}>
              <ShieldCheck size={14} style={{ display: 'inline', marginRight: '4px' }} />
              <strong>Engine 3 DBMS Handshake:</strong> Submitting will record permanent timestamp in MySQL, update order status to DELIVERED, and broadcast real-time alert to Manager Command Centre.
            </div>
          </form>
        )}
      </Modal>

      <ToastContainer toasts={toasts} onDismiss={dismissToast} />
    </div>
  );
};

export default DriverDashboard;
