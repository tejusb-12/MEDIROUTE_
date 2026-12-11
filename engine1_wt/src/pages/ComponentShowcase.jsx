import React, { useState } from 'react';
import {
  Sparkles,
  Layers,
  Send,
  Trash2,
  CheckCircle,
  Truck,
  Activity,
  Package,
  Calendar,
  AlertTriangle,
  MapPin,
  ExternalLink,
} from 'lucide-react';
import { PrimaryButton, SecondaryButton, IconButton } from '../components/common/PrimaryButton';
import { StatusBadge } from '../components/common/StatusBadge';
import { MetricCard } from '../components/common/MetricCard';
import { LoadingSkeleton, EmptyState, ErrorState } from '../components/common/LoadingSkeleton';
import { ConfirmationDialog } from '../components/common/ConfirmationDialog';
import { ToastContainer } from '../components/common/ToastNotification';
import { FormInput, SelectField } from '../components/forms/FormInput';
import { SearchBar } from '../components/forms/SearchBar';
import { PageHeader, SectionHeader } from '../components/layout/PageHeader';
import { DataTable } from '../components/layout/DataTable';
import { Modal, Drawer } from '../components/layout/Modal';

export const ComponentShowcase = () => {
  // Interactive state hooks for components
  const [btnLoading, setBtnLoading] = useState(false);
  const [modalOpen, setModalOpen] = useState(false);
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [dialogOpen, setDialogOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [inputValue, setInputValue] = useState('');
  const [selectValue, setSelectValue] = useState('auto');
  const [toasts, setToasts] = useState([]);

  const addTestToast = (type = 'success') => {
    const id = `toast-${Date.now()}`;
    const newToast = {
      id,
      type,
      title: type === 'success' ? 'Optimization Succeeded' : 'Constraint Notice',
      message:
        type === 'success'
          ? 'Hubballi Central Warehouse routes generated for 5 pharmacies in 1.4s.'
          : 'High volume alert for Dharwad bulk medicine shipment.',
    };
    setToasts((prev) => [...prev, newToast]);
    setTimeout(() => {
      setToasts((prev) => prev.filter((t) => t.id !== id));
    }, 4000);
  };

  const sampleTableColumns = [
    { key: 'id', header: 'Order ID', width: '120px', sortable: true },
    { key: 'pharmacy', header: 'Pharmacy Destination', sortable: true },
    { key: 'items', header: 'Medicine Demand', sortable: false },
    { key: 'window', header: 'Time Window', sortable: true },
    {
      key: 'status',
      header: 'Delivery Status',
      sortable: true,
      render: (val) => <StatusBadge status={val} pulse={val === 'in_transit'} />,
    },
  ];

  const sampleTableData = [
    {
      id: 'MR-101',
      pharmacy: 'KIMS LifeCare Pharmacy (Vidyanagar)',
      items: '50x Insulin Glargine, 20x Ampicillin',
      window: '09:00 - 11:30',
      status: 'delivered',
    },
    {
      id: 'MR-102',
      pharmacy: 'Lifeline Medicos (Court Circle)',
      items: '15x Cold-Chain Vaccines, 80x Paracetamol',
      window: '10:00 - 13:00',
      status: 'in_transit',
    },
    {
      id: 'MR-103',
      pharmacy: 'City Health Pharma (CBT Road)',
      items: '30x Surgical Kits, 40x Amoxicillin',
      window: '11:00 - 14:00',
      status: 'scheduled',
    },
    {
      id: 'MR-104',
      pharmacy: 'Dharwad Central MedStore (Subhas Rd)',
      items: '120x IV Saline Cartons',
      window: '12:00 - 15:30',
      status: 'pending',
    },
    {
      id: 'MR-105',
      pharmacy: 'Jubilee Circle Pharma (Dharwad)',
      items: '25x Pediatric Syrups',
      window: '13:30 - 17:00',
      status: 'pending',
    },
  ];

  return (
    <div className="theme-manager" style={{ padding: 'var(--mr-space-6)', minHeight: '100vh' }}>
      <PageHeader
        title="Engine 1 (WT) — Design System & Component Library"
        subtitle="Commercial-grade logistics design tokens, interactive controls, and dark telemetry primitives."
        breadcrumbs={[
          { label: 'MediRoute', href: '/' },
          { label: 'Design System Foundation' },
        ]}
        actions={
          <div className="flex gap-2">
            <SecondaryButton
              icon={Sparkles}
              variant="outline"
              size="sm"
              onClick={() => addTestToast('info')}
            >
              Trigger Toast
            </SecondaryButton>
            <PrimaryButton
              icon={Layers}
              variant="cyan"
              size="sm"
              onClick={() => setModalOpen(true)}
            >
              Open Modal
            </PrimaryButton>
          </div>
        }
      />

      {/* METRIC CARDS ROW */}
      <div className="mb-6" style={{ marginBottom: 'var(--mr-space-6)' }}>
        <SectionHeader
          title="Telemetry Metric Cards"
          subtitle="Real-time KPI monitors with trend analysis and glowing accents"
        />
        <div className="grid-cols-4">
          <MetricCard
            title="Active Vehicles"
            value="3"
            unit="Fleet Units"
            change="+100%"
            changeType="positive"
            icon={Truck}
            accentColor="cyan"
            subtitle="Cargo Auto, Mini Tempo & Delivery Truck"
          />
          <MetricCard
            title="Orders Scheduled"
            value="18"
            unit="Sample Orders"
            change="100% Feasible"
            changeType="positive"
            icon={Package}
            accentColor="blue"
            subtitle="5 Partner Pharmacies in Hubballi–Dharwad"
          />
          <MetricCard
            title="Algorithm Latency"
            value="1.2"
            unit="Seconds"
            change="-45% vs baseline"
            changeType="positive"
            icon={Activity}
            accentColor="success"
            subtitle="Google OR-Tools VRPTW solver (Engine 2)"
          />
          <MetricCard
            title="Delivery SLA"
            value="98.6"
            unit="%"
            change="+2.4%"
            changeType="positive"
            icon={CheckCircle}
            accentColor="warning"
            subtitle="Within strict delivery time windows"
          />
        </div>
      </div>

      {/* BUTTONS & BADGES */}
      <div className="mb-6" style={{ marginBottom: 'var(--mr-space-6)' }}>
        <SectionHeader
          title="Buttons & Interactive Status Badges"
          subtitle="Primary, secondary, icon buttons and animated status badges"
        />
        <div
          className="telemetry-card"
          style={{ padding: 'var(--mr-space-5)', display: 'flex', flexDirection: 'column', gap: 'var(--mr-space-4)' }}
        >
          <div className="flex items-center gap-3" style={{ flexWrap: 'wrap' }}>
            <PrimaryButton variant="cyan" icon={Send}>
              Dispatch Route (Cyan)
            </PrimaryButton>
            <PrimaryButton variant="blue" icon={Sparkles}>
              Optimize (Blue)
            </PrimaryButton>
            <PrimaryButton variant="success" icon={CheckCircle}>
              Confirm Delivery
            </PrimaryButton>
            <PrimaryButton variant="danger" icon={Trash2}>
              Cancel Route
            </PrimaryButton>
            <PrimaryButton
              variant="cyan"
              loading={btnLoading}
              onClick={() => {
                setBtnLoading(true);
                setTimeout(() => setBtnLoading(false), 2000);
              }}
            >
              Click For Loading State
            </PrimaryButton>
          </div>

          <div className="flex items-center gap-3" style={{ flexWrap: 'wrap' }}>
            <SecondaryButton variant="outline" icon={Layers}>
              Outline Secondary
            </SecondaryButton>
            <SecondaryButton variant="subtle">Subtle Panel</SecondaryButton>
            <SecondaryButton variant="ghost">Ghost Button</SecondaryButton>
            <SecondaryButton disabled>Disabled Button</SecondaryButton>
            <IconButton icon={Sparkles} label="Sparkle" variant="surface" />
            <IconButton icon={ExternalLink} label="External" variant="outline" />
            <IconButton icon={Trash2} label="Delete" variant="ghost" />
          </div>

          <div className="flex items-center gap-3" style={{ flexWrap: 'wrap' }}>
            <StatusBadge status="delivered" pulse />
            <StatusBadge status="in_transit" pulse />
            <StatusBadge status="scheduled" />
            <StatusBadge status="pending" />
            <StatusBadge status="error" label="Constraint Violation" />
            <StatusBadge status="warning" label="Re-plan Required" />
          </div>
        </div>
      </div>

      {/* FORM INPUTS & SEARCH */}
      <div className="mb-6" style={{ marginBottom: 'var(--mr-space-6)' }}>
        <SectionHeader
          title="Form Controls & Search Intelligence"
          subtitle="Custom dark inputs, dropdowns, and search filter bars"
        />
        <div
          className="telemetry-card"
          style={{ padding: 'var(--mr-space-5)' }}
        >
          <div className="grid-cols-3">
            <SearchBar
              value={searchQuery}
              onChange={setSearchQuery}
              placeholder="Search Hubballi pharmacies..."
            />
            <FormInput
              label="Medicine Batch ID"
              placeholder="e.g. BATCH-2026-KA"
              icon={Package}
              value={inputValue}
              onChange={(e) => setInputValue(e.target.value)}
              hint="Format validated for pharmaceutical standards"
            />
            <SelectField
              label="Assigned Vehicle Class"
              value={selectValue}
              onChange={(e) => setSelectValue(e.target.value)}
              options={[
                { value: 'auto', label: 'Cargo Auto (400 kg Payload)' },
                { value: 'tempo', label: 'Mini Tempo (1,000 kg Payload)' },
                { value: 'truck', label: 'Delivery Truck (2,500 kg Payload)' },
              ]}
              hint="Vehicle capacities verified by Engine 2 (DAA)"
            />
          </div>
        </div>
      </div>

      {/* DATA TABLE */}
      <div className="mb-6" style={{ marginBottom: 'var(--mr-space-6)' }}>
        <SectionHeader
          title="Sortable Data Table"
          subtitle="Interactive table with column sorting and status rendering"
          actions={
            <SecondaryButton
              size="sm"
              icon={MapPin}
              variant="outline"
              onClick={() => setDrawerOpen(true)}
            >
              Open Route Drawer
            </SecondaryButton>
          }
        />
        <DataTable
          columns={sampleTableColumns}
          data={sampleTableData}
          keyField="id"
          onRowClick={(row) => {
            addTestToast('info');
          }}
        />
      </div>

      {/* FEEDBACK & EMPTY STATES */}
      <div className="mb-6" style={{ marginBottom: 'var(--mr-space-6)' }}>
        <SectionHeader
          title="Feedback, Skeletons & State Indicators"
          subtitle="Graceful empty, error, and loading skeleton states"
        />
        <div className="grid-cols-3">
          <div className="telemetry-card" style={{ padding: 'var(--mr-space-4)' }}>
            <span style={{ fontSize: '11px', color: 'var(--text-muted)', display: 'block', marginBottom: '8px' }}>
              LOADING SKELETON
            </span>
            <LoadingSkeleton height="36px" count={3} />
          </div>
          <EmptyState
            title="No Unassigned Orders"
            description="All 18 medicine orders are successfully assigned to active delivery routes."
            actionLabel="Review Schedule"
            onAction={() => setModalOpen(true)}
          />
          <ErrorState
            title="Algorithm Feasibility Notice"
            description="Vehicle capacity constraint checked. Solver fallback preserved previous schedule."
            retryLabel="Retry Solve"
            onRetry={() => setDialogOpen(true)}
          />
        </div>
      </div>

      {/* MODAL PREVIEW */}
      <Modal
        isOpen={modalOpen}
        onClose={() => setModalOpen(false)}
        title="Hubballi Central Warehouse Logistics Hub"
        subtitle="Single logistics hub serving 5 Hubballi–Dharwad partner pharmacies"
        footer={
          <>
            <SecondaryButton onClick={() => setModalOpen(false)}>Close</SecondaryButton>
            <PrimaryButton
              variant="cyan"
              onClick={() => {
                setModalOpen(false);
                addTestToast('success');
              }}
            >
              Save Changes
            </PrimaryButton>
          </>
        }
      >
        <p style={{ color: 'var(--text-secondary)', fontSize: 'var(--mr-text-sm)', lineHeight: 1.6 }}>
          <strong>Location:</strong> APMC Commercial Yard, Amargol, Hubballi (PB Road Corridor).<br />
          <strong>Coordinates:</strong> 15.3920° N, 75.0980° E.<br />
          <strong>Fleet Stationed:</strong> 1x Cargo Auto, 1x Mini Tempo, 1x Delivery Truck.<br />
          <strong>Engine Invariant:</strong> Warehouse start and return is strictly guaranteed by Engine 2 (DAA).
        </p>
      </Modal>

      {/* DRAWER PREVIEW */}
      <Drawer
        isOpen={drawerOpen}
        onClose={() => setDrawerOpen(false)}
        title="Delivery Stop Details"
        subtitle="Order #MR-101 • KIMS LifeCare Pharmacy"
        footer={
          <PrimaryButton fullWidth variant="cyan" onClick={() => setDrawerOpen(false)}>
            Close Inspection Drawer
          </PrimaryButton>
        }
      >
        <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--mr-space-3)' }}>
          <StatusBadge status="delivered" />
          <h4 style={{ color: 'var(--text-primary)', marginTop: '8px' }}>KIMS Hospital Campus</h4>
          <p style={{ color: 'var(--text-secondary)', fontSize: 'var(--mr-text-sm)' }}>
            Vidyanagar, Hubballi, Karnataka 580021<br />
            <strong>Contact:</strong> Dr. Patil (+91 836 222 5555)<br />
            <strong>Delivery Window:</strong> 09:00 - 11:30 AM
          </p>
          <div style={{ marginTop: '16px', padding: '12px', background: 'var(--bg-surface-secondary)', borderRadius: '8px' }}>
            <span style={{ fontSize: '11px', color: 'var(--mr-cyan)', fontWeight: 'bold' }}>MEDICINE DEMAND</span>
            <p style={{ fontSize: '13px', color: 'var(--text-primary)', marginTop: '4px' }}>
              • 50x Insulin Glargine Cartons (Cold Chain 2°C - 8°C)<br />
              • 20x Ampicillin Injectables (500mg)
            </p>
          </div>
        </div>
      </Drawer>

      {/* CONFIRMATION DIALOG */}
      <ConfirmationDialog
        isOpen={dialogOpen}
        title="Re-run Optimization Solver?"
        description="This will re-check all constraints with Engine 2 (DAA) and generate updated route timetables."
        confirmLabel="Execute Optimization"
        onConfirm={() => {
          setDialogOpen(false);
          addTestToast('success');
        }}
        onCancel={() => setDialogOpen(false)}
      />

      {/* TOAST CONTAINER */}
      <ToastContainer toasts={toasts} onDismiss={(id) => setToasts((prev) => prev.filter((t) => t.id !== id))} />
    </div>
  );
};

export default ComponentShowcase;

