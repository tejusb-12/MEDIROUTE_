import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  Truck,
  Plus,
  BatteryCharging,
  Gauge,
  Calendar,
  Wrench,
  CheckCircle2,
  Edit,
  ShieldCheck,
  Fuel,
  Users,
  Compass,
} from 'lucide-react';
import { ManagerShell } from '../components/layout/ManagerShell';
import { PageHeader, SectionHeader } from '../components/layout/PageHeader';
import { StatusBadge } from '../components/common/StatusBadge';
import { PrimaryButton, SecondaryButton, IconButton } from '../components/common/PrimaryButton';
import { FormInput, SelectField } from '../components/forms/FormInput';
import { Modal, Drawer } from '../components/layout/Modal';
import { useToast } from '../hooks/useToast';
import { DEV_VEHICLES, DEV_DRIVERS } from '../fixtures/fleetData';
import './vehiclesPage.css';

export const VehiclesPage = () => {
  const navigate = useNavigate();

  const [vehicles, setVehicles] = useState(DEV_VEHICLES);
  const [modalOpen, setModalOpen] = useState(false);
  const [editingVehicle, setEditingVehicle] = useState(null);
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [selectedVehicle, setSelectedVehicle] = useState(null);
  const { toasts, showToast, dismissToast } = useToast();

  // Form Fields
  const [formType, setFormType] = useState('Cargo Auto');
  const [formReg, setFormReg] = useState('');
  const [formModel, setFormModel] = useState('');
  const [formCapacity, setFormCapacity] = useState('400');
  const [formFuelType, setFormFuelType] = useState('Electric / CNG');
  const [formStatus, setFormStatus] = useState('AVAILABLE');
  const [formDriverId, setFormDriverId] = useState(DEV_DRIVERS[0].id);
  const [formServiceDue, setFormServiceDue] = useState('2026-12-30');

  const handleOpenAddModal = () => {
    setEditingVehicle(null);
    setFormType('Cargo Auto');
    setFormReg('');
    setFormModel('Piaggio Ape E-City');
    setFormCapacity('400');
    setFormFuelType('Electric / CNG');
    setFormStatus('AVAILABLE');
    setFormDriverId(DEV_DRIVERS[0].id);
    setFormServiceDue('2026-12-30');
    setModalOpen(true);
  };

  const handleOpenEditModal = (vehicle, e) => {
    if (e) e.stopPropagation();
    setEditingVehicle(vehicle);
    setFormType(vehicle.type);
    setFormReg(vehicle.regNumber);
    setFormModel(vehicle.model);
    setFormCapacity(vehicle.capacityKg.toString());
    setFormFuelType(vehicle.fuelType);
    setFormStatus(vehicle.status);
    setFormDriverId(vehicle.assignedDriverId || DEV_DRIVERS[0].id);
    setFormServiceDue(vehicle.nextServiceDue || '2026-12-30');
    setModalOpen(true);
  };

  const handleSaveVehicle = (e) => {
    e.preventDefault();
    if (!formReg || !formCapacity) {
      showToast('Validation Error', 'Registration number and capacity are required.', 'warning');
      return;
    }

    const assignedDriver = DEV_DRIVERS.find((d) => d.id === formDriverId);
    const assignedDriverName = assignedDriver ? assignedDriver.name : 'Unassigned';
    const capNum = parseInt(formCapacity, 10) || 400;

    let classCode = 'CLASS_A';
    let suit = 'Agile navigation in narrow commercial bazaars (CBT / Durgad Bail)';
    if (formType === 'Mini Tempo') {
      classCode = 'CLASS_B';
      suit = 'Versatile mid-tier suburban routes & Vidyanagar campus transit';
    } else if (formType === 'Delivery Truck') {
      classCode = 'CLASS_C';
      suit = 'High-volume intercity transit between Hubballi Warehouse & Dharwad';
    }

    if (editingVehicle) {
      setVehicles((prev) =>
        prev.map((v) =>
          v.id === editingVehicle.id
            ? {
                ...v,
                type: formType,
                classCode,
                regNumber: formReg,
                model: formModel,
                capacityKg: capNum,
                fuelType: formFuelType,
                status: formStatus,
                assignedDriverId: formDriverId,
                assignedDriverName: assignedDriverName,
                nextServiceDue: formServiceDue,
                suitability: suit,
              }
            : v
        )
      );
      showToast('Vehicle Updated', `${formReg} fleet specs updated.`, 'success');
    } else {
      const newVehicle = {
        id: `VEH-0${vehicles.length + 1}`,
        type: formType,
        classCode,
        regNumber: formReg,
        model: formModel || `${formType} Fleet Unit`,
        capacityKg: capNum,
        currentPayloadKg: 0,
        fuelType: formFuelType,
        status: formStatus,
        assignedDriverId: formDriverId,
        assignedDriverName: assignedDriverName,
        currentRouteId: 'Unassigned',
        odometerKm: 1200,
        batteryFuelLevel: '100%',
        nextServiceDue: formServiceDue,
        suitability: suit,
      };

      setVehicles((prev) => [...prev, newVehicle]);
      showToast('Vehicle Added', `${formReg} added to Hubballi warehouse fleet.`, 'success');
    }

    setModalOpen(false);
  };

  return (
    <ManagerShell
      toasts={toasts}
      onDismissToast={dismissToast}
      onTriggerReplan={() => navigate('/manager/scheduler')}
      onOpenNewOrder={() => navigate('/manager/orders')}
    >
      <PageHeader
            title="Vehicle Fleet Operations"
            subtitle="Manage authorized transport vehicles stationed at Hubballi Central Warehouse: Cargo Autos, Mini Tempos, and Delivery Trucks."
            badge={<StatusBadge status="success" label="3 Fleet Classes Active" />}
            breadcrumbs={[
              { label: 'Command Centre', href: '/manager' },
              { label: 'Vehicles' },
            ]}
            actions={
              <PrimaryButton
                size="md"
                variant="cyan"
                icon={Plus}
                onClick={handleOpenAddModal}
              >
                Register Vehicle
              </PrimaryButton>
            }
          />

          {/* DAA CAPACITY CONSTRAINTS BANNER */}
          <div className="mr-vehicle-constraint-strip telemetry-card mb-6">
            <ShieldCheck size={18} className="text-cyan" />
            <div>
              <strong>DAA Capacity Invariant Enforced:</strong>
              <span>
                Engine 2 (DAA) verifies that cumulative order weights never exceed vehicle rated payload
                (Auto: 400kg, Tempo: 1,000kg, Truck: 2,500kg).
              </span>
            </div>
          </div>

          {/* 3 VEHICLE CLASS CARDS */}
          <div className="mr-vehicles-fleet-grid mb-6">
            {vehicles.map((v) => {
              const utilPct = Math.round((v.currentPayloadKg / v.capacityKg) * 100);
              const isAuto = v.type === 'Cargo Auto';
              const isTempo = v.type === 'Mini Tempo';

              return (
                <motion.div
                  key={v.id}
                  layout
                  whileHover={{ y: -4 }}
                  onClick={() => {
                    setSelectedVehicle(v);
                    setDrawerOpen(true);
                  }}
                  className="telemetry-card mr-vehicle-card"
                >
                  <div className="mr-vehicle-card-header">
                    <div className="flex items-center gap-3">
                      <div className={`mr-vehicle-icon-box ${isAuto ? 'box-auto' : isTempo ? 'box-tempo' : 'box-truck'}`}>
                        <Truck size={24} />
                      </div>
                      <div>
                        <span className="mr-vehicle-class-tag">{v.classCode} • {v.type.toUpperCase()}</span>
                        <h3 className="mr-vehicle-reg">{v.regNumber}</h3>
                      </div>
                    </div>
                    <StatusBadge
                      status={v.status === 'ACTIVE_TRANSIT' ? 'in_transit' : v.status === 'AVAILABLE' ? 'success' : 'error'}
                      label={v.status.replace('_', ' ')}
                      pulse={v.status === 'ACTIVE_TRANSIT'}
                    />
                  </div>

                  <p className="mr-vehicle-model-desc">{v.model} • {v.fuelType}</p>

                  {/* CAPACITY & PAYLOAD UTILIZATION GAUGE */}
                  <div className="mr-vehicle-payload-box">
                    <div className="flex items-center justify-between mb-1">
                      <span className="payload-label">Current Loaded Payload:</span>
                      <strong className="payload-val text-cyan">
                        {v.currentPayloadKg} / {v.capacityKg} kg ({utilPct}%)
                      </strong>
                    </div>
                    <div className="payload-track">
                      <div
                        className="payload-fill"
                        style={{
                          width: `${utilPct}%`,
                          background: utilPct > 80 ? 'var(--mr-status-warning)' : 'var(--mr-gradient-brand)',
                        }}
                      />
                    </div>
                  </div>

                  {/* SPECS GRID */}
                  <div className="mr-vehicle-specs-row">
                    <div className="v-spec-pill">
                      <Users size={12} className="text-cyan" />
                      <span>Driver: <strong>{v.assignedDriverName}</strong></span>
                    </div>
                    <div className="v-spec-pill">
                      <BatteryCharging size={12} className="text-success" />
                      <span>Level: <strong>{v.batteryFuelLevel}</strong></span>
                    </div>
                    <div className="v-spec-pill">
                      <Gauge size={12} className="text-muted" />
                      <span>Odo: <strong>{v.odometerKm} km</strong></span>
                    </div>
                  </div>

                  <p className="mr-vehicle-suitability-note">
                    {v.suitability}
                  </p>

                  <div className="mr-vehicle-card-footer">
                    <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>
                      Next Service: {v.nextServiceDue}
                    </span>
                    <SecondaryButton
                      size="sm"
                      variant="ghost"
                      onClick={(e) => handleOpenEditModal(v, e)}
                    >
                      Edit Fleet Specs
                    </SecondaryButton>
                  </div>
                </motion.div>
              );
            })}
          </div>
      {/* ADD / EDIT VEHICLE MODAL */}
      <Modal
        isOpen={modalOpen}
        onClose={() => setModalOpen(false)}
        title={editingVehicle ? `Edit Fleet Specs: ${editingVehicle.regNumber}` : 'Register Logistics Vehicle'}
        subtitle="Station vehicle at Hubballi Central Warehouse (APMC Amargol)"
        maxWidth="540px"
        footer={
          <>
            <SecondaryButton onClick={() => setModalOpen(false)}>Cancel</SecondaryButton>
            <PrimaryButton variant="cyan" onClick={handleSaveVehicle}>
              {editingVehicle ? 'Save Fleet Specs' : 'Register Vehicle'}
            </PrimaryButton>
          </>
        }
      >
        <form onSubmit={handleSaveVehicle} className="mr-vehicle-form">
          <div className="grid-cols-2">
            <SelectField
              label="Vehicle Category Class"
              value={formType}
              onChange={(e) => {
                const t = e.target.value;
                setFormType(t);
                if (t === 'Cargo Auto') {
                  setFormCapacity('400');
                  setFormFuelType('Electric / CNG');
                  setFormModel('Piaggio Ape E-City Max');
                } else if (t === 'Mini Tempo') {
                  setFormCapacity('1000');
                  setFormFuelType('Electric');
                  setFormModel('Tata Ace Gold EV');
                } else {
                  setFormCapacity('2500');
                  setFormFuelType('Diesel (Euro VI)');
                  setFormModel('Tata 407 SFC Turbo');
                }
              }}
              options={[
                { value: 'Cargo Auto', label: 'Cargo Auto (400 kg Limit)' },
                { value: 'Mini Tempo', label: 'Mini Tempo (1,000 kg Limit)' },
                { value: 'Delivery Truck', label: 'Delivery Truck (2,500 kg Limit)' },
              ]}
              required
            />
            <FormInput
              label="Registration Number"
              placeholder="e.g. KA-25-EA-1004"
              value={formReg}
              onChange={(e) => setFormReg(e.target.value)}
              required
            />
          </div>

          <div className="grid-cols-2">
            <FormInput
              label="Manufacturer / Model"
              placeholder="e.g. Tata Ace EV"
              value={formModel}
              onChange={(e) => setFormModel(e.target.value)}
              required
            />
            <FormInput
              label="Rated Payload Capacity (kg)"
              type="number"
              placeholder="400"
              value={formCapacity}
              onChange={(e) => setFormCapacity(e.target.value)}
              hint="Strict constraint checked by Engine 2"
              required
            />
          </div>

          <div className="grid-cols-2">
            <FormInput
              label="Powertrain / Fuel"
              placeholder="Electric / Diesel"
              value={formFuelType}
              onChange={(e) => setFormFuelType(e.target.value)}
              required
            />
            <SelectField
              label="Fleet Duty Status"
              value={formStatus}
              onChange={(e) => setFormStatus(e.target.value)}
              options={[
                { value: 'AVAILABLE', label: 'Available at Warehouse' },
                { value: 'ACTIVE_TRANSIT', label: 'Active on Road' },
                { value: 'MAINTENANCE', label: 'Under Maintenance' },
              ]}
            />
          </div>

          <div className="grid-cols-2">
            <SelectField
              label="Assigned Primary Driver"
              value={formDriverId}
              onChange={(e) => setFormDriverId(e.target.value)}
              options={DEV_DRIVERS.map((d) => ({
                value: d.id,
                label: `${d.name} (${d.id})`,
              }))}
            />
            <FormInput
              label="Next Inspection Due"
              type="date"
              value={formServiceDue}
              onChange={(e) => setFormServiceDue(e.target.value)}
            />
          </div>
        </form>
      </Modal>

      {/* VEHICLE INSPECTION DRAWER */}
      <Drawer
        isOpen={drawerOpen}
        onClose={() => setDrawerOpen(false)}
        title={selectedVehicle ? `${selectedVehicle.type} (${selectedVehicle.regNumber})` : 'Vehicle Details'}
        subtitle={selectedVehicle ? selectedVehicle.model : ''}
        footer={
          <PrimaryButton fullWidth variant="cyan" onClick={() => setDrawerOpen(false)}>
            Close Inspection Drawer
          </PrimaryButton>
        }
      >
        {selectedVehicle && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--mr-space-4)' }}>
            <div className="flex items-center justify-between">
              <span className="mr-vehicle-class-tag">{selectedVehicle.classCode}</span>
              <StatusBadge status={selectedVehicle.status === 'ACTIVE_TRANSIT' ? 'in_transit' : 'success'} />
            </div>

            <div style={{ padding: '12px', background: 'var(--bg-surface-secondary)', borderRadius: '8px' }}>
              <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>HOME STATION:</span>
              <p style={{ fontSize: '13px', color: 'var(--text-primary)', fontWeight: 'bold', marginTop: '2px' }}>
                Hubballi Central Warehouse (APMC Amargol)
              </p>
              <span style={{ fontSize: '12px', color: 'var(--text-secondary)' }}>All routes strictly depart from and return here.</span>
            </div>

            <div className="grid-cols-2">
              <div style={{ padding: '10px', background: 'var(--bg-surface-secondary)', borderRadius: '8px' }}>
                <span style={{ fontSize: '10.5px', color: 'var(--text-muted)' }}>MAX PAYLOAD:</span>
                <p style={{ fontSize: '14px', color: 'var(--mr-cyan)', fontWeight: 'bold' }}>
                  {selectedVehicle.capacityKg} kg
                </p>
              </div>
              <div style={{ padding: '10px', background: 'var(--bg-surface-secondary)', borderRadius: '8px' }}>
                <span style={{ fontSize: '10.5px', color: 'var(--text-muted)' }}>CURRENT LOAD:</span>
                <p style={{ fontSize: '14px', color: 'var(--mr-status-success)', fontWeight: 'bold' }}>
                  {selectedVehicle.currentPayloadKg} kg
                </p>
              </div>
            </div>

            <div style={{ padding: '12px', background: 'var(--bg-surface-secondary)', borderRadius: '8px' }}>
              <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>ASSIGNED DRIVER:</span>
              <p style={{ fontSize: '13px', color: 'var(--text-primary)', fontWeight: 'bold' }}>
                {selectedVehicle.assignedDriverName}
              </p>
            </div>

            <div style={{ padding: '12px', background: 'var(--bg-surface-secondary)', borderRadius: '8px' }}>
              <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>ROUTE SUITABILITY:</span>
              <p style={{ fontSize: '12.5px', color: 'var(--text-secondary)', marginTop: '2px' }}>
                {selectedVehicle.suitability}
              </p>
            </div>
          </div>
        )}
      </Drawer>
    </ManagerShell>
  );
};

export default VehiclesPage;
