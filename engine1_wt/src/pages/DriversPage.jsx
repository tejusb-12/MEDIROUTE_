import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  Users,
  Plus,
  Phone,
  Mail,
  Truck,
  Clock,
  ShieldCheck,
  CheckCircle2,
  Navigation,
  Edit,
  LayoutGrid,
  Table as TableIcon,
  Star,
  Activity,
  AlertCircle,
} from 'lucide-react';
import { ManagerShell } from '../components/layout/ManagerShell';
import { PageHeader, SectionHeader } from '../components/layout/PageHeader';
import { StatusBadge } from '../components/common/StatusBadge';
import { PrimaryButton, SecondaryButton, IconButton } from '../components/common/PrimaryButton';
import { FormInput, SelectField } from '../components/forms/FormInput';
import { DataTable } from '../components/layout/DataTable';
import { Modal, Drawer } from '../components/layout/Modal';
import { useToast } from '../hooks/useToast';
import { DEV_DRIVERS, DEV_VEHICLES } from '../fixtures/fleetData';
import './driversPage.css';

export const DriversPage = () => {
  const navigate = useNavigate();

  const [drivers, setDrivers] = useState(DEV_DRIVERS);
  const [viewMode, setViewMode] = useState('CARDS');
  const [modalOpen, setModalOpen] = useState(false);
  const [editingDriver, setEditingDriver] = useState(null);
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [selectedDriver, setSelectedDriver] = useState(null);
  const { toasts, showToast, dismissToast } = useToast();

  // Form Fields
  const [formName, setFormName] = useState('');
  const [formPhone, setFormPhone] = useState('');
  const [formEmail, setFormEmail] = useState('');
  const [formLicense, setFormLicense] = useState('');
  const [formStatus, setFormStatus] = useState('AVAILABLE');
  const [formShiftStart, setFormShiftStart] = useState('08:00');
  const [formShiftEnd, setFormShiftEnd] = useState('16:00');
  const [formVehicleId, setFormVehicleId] = useState(DEV_VEHICLES[0].id);
  const [formEmergency, setFormEmergency] = useState('');

  const handleOpenAddModal = () => {
    setEditingDriver(null);
    setFormName('');
    setFormPhone('');
    setFormEmail('');
    setFormLicense('');
    setFormStatus('AVAILABLE');
    setFormShiftStart('08:00');
    setFormShiftEnd('16:00');
    setFormVehicleId(DEV_VEHICLES[0].id);
    setFormEmergency('');
    setModalOpen(true);
  };

  const handleOpenEditModal = (driver, e) => {
    if (e) e.stopPropagation();
    setEditingDriver(driver);
    setFormName(driver.name);
    setFormPhone(driver.phone);
    setFormEmail(driver.email);
    setFormLicense(driver.licenseNumber);
    setFormStatus(driver.status);
    setFormShiftStart(driver.shiftStart);
    setFormShiftEnd(driver.shiftEnd);
    setFormVehicleId(driver.assignedVehicleId || DEV_VEHICLES[0].id);
    setFormEmergency(driver.emergencyContact);
    setModalOpen(true);
  };

  const handleSaveDriver = (e) => {
    e.preventDefault();
    if (!formName || !formPhone || !formLicense) {
      showToast('Validation Error', 'Please complete all required fields.', 'warning');
      return;
    }

    const assignedVeh = DEV_VEHICLES.find((v) => v.id === formVehicleId);
    const assignedVehName = assignedVeh ? `${assignedVeh.type} (${assignedVeh.regNumber})` : 'Unassigned';

    if (editingDriver) {
      setDrivers((prev) =>
        prev.map((d) =>
          d.id === editingDriver.id
            ? {
                ...d,
                name: formName,
                phone: formPhone,
                email: formEmail,
                licenseNumber: formLicense,
                status: formStatus,
                shiftStart: formShiftStart,
                shiftEnd: formShiftEnd,
                assignedVehicleId: formVehicleId,
                assignedVehicleName: assignedVehName,
                emergencyContact: formEmergency,
              }
            : d
        )
      );
      showToast('Driver Profile Updated', `${formName}'s details saved.`, 'success');
    } else {
      const newDriver = {
        id: `DRV-0${drivers.length + 1}`,
        name: formName,
        phone: formPhone,
        email: formEmail || `${formName.toLowerCase().replace(/\s+/g, '.')}@mediroute.in`,
        licenseNumber: formLicense,
        status: formStatus,
        shiftStart: formShiftStart,
        shiftEnd: formShiftEnd,
        shiftHoursMax: 8,
        hoursCompletedToday: 0,
        assignedVehicleId: formVehicleId,
        assignedVehicleName: assignedVehName,
        currentRouteId: 'Pending Assignment',
        completedStops: 0,
        totalStops: 0,
        rating: 5.0,
        emergencyContact: formEmergency,
      };

      setDrivers((prev) => [...prev, newDriver]);
      showToast('Driver Onboarded', `${formName} added to Hubballi dispatch personnel.`, 'success');
    }

    setModalOpen(false);
  };

  const tableColumns = [
    { key: 'id', header: 'Callsign ID', width: '100px', sortable: true },
    { key: 'name', header: 'Driver Name', sortable: true },
    { key: 'phone', header: 'Phone Contact', sortable: false },
    { key: 'assignedVehicleName', header: 'Assigned Vehicle', sortable: true },
    {
      key: 'shift',
      header: 'Shift Hours (8h Cap)',
      sortable: true,
      render: (_, row) => `${row.shiftStart} - ${row.shiftEnd}`,
    },
    {
      key: 'progress',
      header: 'Delivery Progress',
      render: (_, row) => (
        <span style={{ fontSize: '12px', fontWeight: 'bold' }}>
          {row.completedStops} / {row.totalStops} Stops
        </span>
      ),
    },
    {
      key: 'status',
      header: 'Duty Status',
      sortable: true,
      render: (val) => (
        <StatusBadge
          status={val === 'ON_ROUTE' ? 'in_transit' : val === 'AVAILABLE' ? 'success' : 'neutral'}
          label={val.replace('_', ' ')}
          pulse={val === 'ON_ROUTE'}
        />
      ),
    },
    {
      key: 'actions',
      header: 'Actions',
      width: '90px',
      render: (_, row) => (
        <div className="flex items-center gap-1" onClick={(e) => e.stopPropagation()}>
          <IconButton
            icon={Edit}
            label="Edit Driver"
            size="sm"
            variant="ghost"
            onClick={(e) => handleOpenEditModal(row, e)}
          />
        </div>
      ),
    },
  ];

  return (
    <ManagerShell
      toasts={toasts}
      onDismissToast={dismissToast}
      onTriggerReplan={() => navigate('/manager/scheduler')}
      onOpenNewOrder={() => navigate('/manager/orders')}
    >
      <PageHeader
            title="Driver Fleet Personnel"
            subtitle="Supervise active delivery drivers, manage shift limits, working hours, vehicle assignments, and delivery execution."
            badge={<StatusBadge status="success" label="3 Drivers On Active Roster" />}
            breadcrumbs={[
              { label: 'Command Centre', href: '/manager' },
              { label: 'Drivers' },
            ]}
            actions={
              <div className="flex gap-2">
                <div className="mr-view-mode-toggle">
                  <button
                    type="button"
                    className={`toggle-btn ${viewMode === 'CARDS' ? 'active' : ''}`}
                    onClick={() => setViewMode('CARDS')}
                    aria-label="Cards view"
                  >
                    <LayoutGrid size={15} />
                  </button>
                  <button
                    type="button"
                    className={`toggle-btn ${viewMode === 'TABLE' ? 'active' : ''}`}
                    onClick={() => setViewMode('TABLE')}
                    aria-label="Table view"
                  >
                    <TableIcon size={15} />
                  </button>
                </div>

                <PrimaryButton
                  size="md"
                  variant="cyan"
                  icon={Plus}
                  onClick={handleOpenAddModal}
                >
                  Onboard Driver
                </PrimaryButton>
              </div>
            }
          />

          {/* DRIVER WORKING HOURS CONSTRAINT BANNER */}
          <div className="mr-driver-constraint-strip telemetry-card mb-6">
            <Clock size={16} className="text-cyan" />
            <div>
              <strong>DAA Constraint Checked: 8-Hour Maximum Driver Shift</strong>
              <span>Algorithm enforces resting periods and maximum daily duty ceiling for all Hubballi–Dharwad transit runs.</span>
            </div>
          </div>

          {/* CARDS VIEW */}
          {viewMode === 'CARDS' ? (
            <div className="mr-drivers-cards-grid mb-6">
              {drivers.map((driver) => {
                const progressPct =
                  driver.totalStops > 0 ? (driver.completedStops / driver.totalStops) * 100 : 0;

                return (
                  <motion.div
                    key={driver.id}
                    layout
                    whileHover={{ y: -4 }}
                    onClick={() => {
                      setSelectedDriver(driver);
                      setDrawerOpen(true);
                    }}
                    className="telemetry-card mr-driver-profile-card"
                  >
                    <div className="mr-driver-card-header">
                      <div className="flex items-center gap-3">
                        <div className="mr-driver-avatar">
                          <span>{driver.name.split(' ').map((n) => n[0]).join('')}</span>
                        </div>
                        <div>
                          <h3 className="mr-driver-name-title">{driver.name}</h3>
                          <span className="mr-driver-callsign">{driver.id} • Lic: {driver.licenseNumber}</span>
                        </div>
                      </div>
                      <StatusBadge
                        status={driver.status === 'ON_ROUTE' ? 'in_transit' : driver.status === 'AVAILABLE' ? 'success' : 'neutral'}
                        label={driver.status.replace('_', ' ')}
                        pulse={driver.status === 'ON_ROUTE'}
                      />
                    </div>

                    <div className="mr-driver-card-body">
                      <div className="mr-driver-info-row">
                        <Phone size={13} className="text-cyan" />
                        <span>{driver.phone}</span>
                      </div>
                      <div className="mr-driver-info-row">
                        <Truck size={13} className="text-blue" />
                        <span>Assigned: <strong>{driver.assignedVehicleName}</strong></span>
                      </div>
                      <div className="mr-driver-info-row">
                        <Clock size={13} className="text-muted" />
                        <span>Shift: {driver.shiftStart} - {driver.shiftEnd} ({driver.shiftHoursMax}h Cap)</span>
                      </div>
                    </div>

                    {/* DELIVERY PROGRESS BAR */}
                    <div className="mr-driver-card-progress">
                      <div className="flex items-center justify-between mb-1">
                        <span className="progress-label">Today's Route Progress:</span>
                        <span className="progress-val">
                          {driver.completedStops} / {driver.totalStops} Stops ({Math.round(progressPct)}%)
                        </span>
                      </div>
                      <div className="progress-track">
                        <div className="progress-fill" style={{ width: `${progressPct}%` }} />
                      </div>
                    </div>

                    <div className="mr-driver-card-footer">
                      <div className="flex items-center gap-1">
                        <Star size={13} className="text-warning" fill="#F5AD42" />
                        <span style={{ fontSize: '12px', fontWeight: 'bold', color: 'var(--text-primary)' }}>
                          {driver.rating}
                        </span>
                        <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>/ 5.0 Rating</span>
                      </div>

                      <SecondaryButton
                        size="sm"
                        variant="ghost"
                        onClick={(e) => handleOpenEditModal(driver, e)}
                      >
                        Edit Profile
                      </SecondaryButton>
                    </div>
                  </motion.div>
                );
              })}
            </div>
          ) : (
            <div className="mb-6">
              <DataTable
                columns={tableColumns}
                data={drivers}
                keyField="id"
                onRowClick={(row) => {
                  setSelectedDriver(row);
                  setDrawerOpen(true);
                }}
              />
            </div>
          )}
      {/* ADD / EDIT DRIVER MODAL */}
      <Modal
        isOpen={modalOpen}
        onClose={() => setModalOpen(false)}
        title={editingDriver ? `Edit: ${editingDriver.name}` : 'Onboard Logistics Driver'}
        subtitle="Manage driving credentials and assign vehicles from Hubballi Central Warehouse"
        maxWidth="540px"
        footer={
          <>
            <SecondaryButton onClick={() => setModalOpen(false)}>Cancel</SecondaryButton>
            <PrimaryButton variant="cyan" onClick={handleSaveDriver}>
              {editingDriver ? 'Save Changes' : 'Onboard Driver'}
            </PrimaryButton>
          </>
        }
      >
        <form onSubmit={handleSaveDriver} className="mr-driver-form">
          <FormInput
            label="Driver Full Name"
            placeholder="e.g. Anand Patil"
            value={formName}
            onChange={(e) => setFormName(e.target.value)}
            required
          />

          <div className="grid-cols-2">
            <FormInput
              label="Contact Phone"
              placeholder="+91 98450..."
              value={formPhone}
              onChange={(e) => setFormPhone(e.target.value)}
              required
            />
            <FormInput
              label="Commercial License ID"
              placeholder="KA25-2020..."
              value={formLicense}
              onChange={(e) => setFormLicense(e.target.value)}
              required
            />
          </div>

          <div className="grid-cols-2">
            <SelectField
              label="Duty Status"
              value={formStatus}
              onChange={(e) => setFormStatus(e.target.value)}
              options={[
                { value: 'AVAILABLE', label: 'Available for Dispatch' },
                { value: 'ON_ROUTE', label: 'On Active Route' },
                { value: 'OFF_DUTY', label: 'Off Duty' },
              ]}
            />
            <SelectField
              label="Assigned Vehicle Class"
              value={formVehicleId}
              onChange={(e) => setFormVehicleId(e.target.value)}
              options={DEV_VEHICLES.map((v) => ({
                value: v.id,
                label: `${v.type} — ${v.regNumber} (${v.capacityKg}kg)`,
              }))}
            />
          </div>

          <div className="grid-cols-2">
            <FormInput
              label="Shift Start"
              type="time"
              value={formShiftStart}
              onChange={(e) => setFormShiftStart(e.target.value)}
              required
            />
            <FormInput
              label="Shift End (Max 8 Hours)"
              type="time"
              value={formShiftEnd}
              onChange={(e) => setFormShiftEnd(e.target.value)}
              required
            />
          </div>

          <FormInput
            label="Emergency Contact Info"
            placeholder="Name, Relationship & Phone Number"
            value={formEmergency}
            onChange={(e) => setFormEmergency(e.target.value)}
          />
        </form>
      </Modal>

      {/* DRIVER INSPECTION DRAWER */}
      <Drawer
        isOpen={drawerOpen}
        onClose={() => setDrawerOpen(false)}
        title={selectedDriver?.name || 'Driver Telemetry'}
        subtitle={`Driver Callsign: ${selectedDriver?.id || ''}`}
        footer={
          <PrimaryButton fullWidth variant="cyan" onClick={() => setDrawerOpen(false)}>
            Close Inspection Drawer
          </PrimaryButton>
        }
      >
        {selectedDriver && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--mr-space-4)' }}>
            <div className="flex items-center justify-between">
              <span style={{ fontSize: '12px', color: 'var(--text-muted)' }}>DUTY STATE:</span>
              <StatusBadge
                status={selectedDriver.status === 'ON_ROUTE' ? 'in_transit' : 'success'}
                label={selectedDriver.status.replace('_', ' ')}
                pulse={selectedDriver.status === 'ON_ROUTE'}
              />
            </div>

            <div style={{ padding: '12px', background: 'var(--bg-surface-secondary)', borderRadius: '8px' }}>
              <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>ASSIGNED VEHICLE:</span>
              <p style={{ fontSize: '14px', color: 'var(--text-primary)', fontWeight: 'bold', marginTop: '2px' }}>
                {selectedDriver.assignedVehicleName}
              </p>
            </div>

            <div className="grid-cols-2">
              <div style={{ padding: '10px', background: 'var(--bg-surface-secondary)', borderRadius: '8px' }}>
                <span style={{ fontSize: '10.5px', color: 'var(--text-muted)' }}>SHIFT HOURS:</span>
                <p style={{ fontSize: '13px', color: 'var(--mr-cyan)', fontWeight: 'bold' }}>
                  {selectedDriver.shiftStart} - {selectedDriver.shiftEnd}
                </p>
              </div>
              <div style={{ padding: '10px', background: 'var(--bg-surface-secondary)', borderRadius: '8px' }}>
                <span style={{ fontSize: '10.5px', color: 'var(--text-muted)' }}>HOURS LOGGED:</span>
                <p style={{ fontSize: '13px', color: 'var(--text-primary)', fontWeight: 'bold' }}>
                  {selectedDriver.hoursCompletedToday} / {selectedDriver.shiftHoursMax} hrs
                </p>
              </div>
            </div>

            <div style={{ padding: '12px', background: 'var(--bg-surface-secondary)', borderRadius: '8px' }}>
              <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>CONTACT & EMERGENCY:</span>
              <p style={{ fontSize: '13px', color: 'var(--text-primary)', fontWeight: 'bold' }}>{selectedDriver.phone}</p>
              <span style={{ fontSize: '12px', color: 'var(--text-secondary)' }}>Emergency: {selectedDriver.emergencyContact}</span>
            </div>
          </div>
        )}
      </Drawer>
    </ManagerShell>
  );
};

export default DriversPage;
