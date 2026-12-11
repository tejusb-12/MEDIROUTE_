import React, { useState } from 'react';
import { Check } from 'lucide-react';
import { ManagerShell } from '../components/layout/ManagerShell';
import { PageHeader, SectionHeader } from '../components/layout/PageHeader';
import { StatusBadge } from '../components/common/StatusBadge';
import { FormInput, SelectField } from '../components/forms/FormInput';
import { PrimaryButton, SecondaryButton } from '../components/common/PrimaryButton';
import { useToast } from '../hooks/useToast';
import { DEV_WAREHOUSE } from '../fixtures/pharmaciesData';

export const SettingsPage = () => {
  const [warehouseName, setWarehouseName] = useState(DEV_WAREHOUSE.name);
  const [warehouseAddress, setWarehouseAddress] = useState(DEV_WAREHOUSE.address);
  const [warehouseLat, setWarehouseLat] = useState('15.3920');
  const [warehouseLng, setWarehouseLng] = useState('75.0980');
  const [maxDriverHours, setMaxDriverHours] = useState('8');
  const [solverTimeout, setSolverTimeout] = useState('30');
  const [routingProvider, setRoutingProvider] = useState('OSRM');
  const { toasts, showToast, dismissToast } = useToast();

  const handleSaveSettings = (e) => {
    e.preventDefault();
    showToast('Settings Saved', 'Warehouse and optimization parameters updated.', 'success');
  };

  return (
    <ManagerShell toasts={toasts} onDismissToast={dismissToast}>
          <PageHeader
            title="System & Logistics Configuration"
            subtitle="Configure central warehouse origin, operational shift bounds, and algorithmic solver parameters."
            badge={<StatusBadge status="success" label="Active Config Synced" />}
            breadcrumbs={[
              { label: 'Command Centre', href: '/manager' },
              { label: 'Settings' },
            ]}
          />

          <form onSubmit={handleSaveSettings}>
            {/* WAREHOUSE ORIGIN CONFIGURATION */}
            <div className="telemetry-card mb-6" style={{ padding: 'var(--mr-space-5)' }}>
              <SectionHeader
                title="Central Warehouse Geographic Origin"
                subtitle="Primary distribution hub for all medicine deliveries across Hubballi–Dharwad (Termed strictly WAREHOUSE)"
              />

              <div className="mr-order-form">
                <FormInput
                  label="Warehouse Official Name"
                  value={warehouseName}
                  onChange={(e) => setWarehouseName(e.target.value)}
                  required
                />
                <FormInput
                  label="Warehouse Address"
                  value={warehouseAddress}
                  onChange={(e) => setWarehouseAddress(e.target.value)}
                  required
                />
                <div className="grid-cols-2">
                  <FormInput
                    label="Warehouse Latitude"
                    value={warehouseLat}
                    onChange={(e) => setWarehouseLat(e.target.value)}
                    hint="GPS reference for Amargol APMC corridor"
                    required
                  />
                  <FormInput
                    label="Warehouse Longitude"
                    value={warehouseLng}
                    onChange={(e) => setWarehouseLng(e.target.value)}
                    hint="GPS reference for Amargol APMC corridor"
                    required
                  />
                </div>
              </div>
            </div>

            {/* ENGINE 2 (DAA) PARAMETERS */}
            <div className="telemetry-card mb-6" style={{ padding: 'var(--mr-space-5)' }}>
              <SectionHeader
                title="Engine 2 (DAA) Optimization Parameters"
                subtitle="Mathematical constraints and road network matrix providers"
              />

              <div className="mr-order-form">
                <div className="grid-cols-2">
                  <FormInput
                    label="Driver Daily Shift Ceiling (Hours)"
                    type="number"
                    value={maxDriverHours}
                    onChange={(e) => setMaxDriverHours(e.target.value)}
                    hint="Hard constraint: 8 hours maximum duty"
                    required
                  />
                  <FormInput
                    label="Solver Time Limit (Seconds)"
                    type="number"
                    value={solverTimeout}
                    onChange={(e) => setSolverTimeout(e.target.value)}
                    hint="Non-Functional Requirement (NFR4): 30s target"
                    required
                  />
                </div>

                <SelectField
                  label="Road Routing Network Provider"
                  value={routingProvider}
                  onChange={(e) => setRoutingProvider(e.target.value)}
                  options={[
                    { value: 'OSRM', label: 'Open Source Routing Machine (OSRM) Real Road Network' },
                    { value: 'HAVERSINE_FALLBACK', label: 'Local Haversine Geometric Distance Matrix Fallback' },
                  ]}
                  hint="Ensures algorithm execution even during offline or restricted connectivity"
                />
              </div>

              <div style={{ marginTop: 'var(--mr-space-6)', display: 'flex', justifyContent: 'flex-end', gap: '8px' }}>
                <SecondaryButton onClick={() => showToast('Reset', 'Restored default settings.', 'info')}>
                  Restore Defaults
                </SecondaryButton>
                <PrimaryButton type="submit" variant="cyan" icon={Check}>
                  Save System Configuration
                </PrimaryButton>
              </div>
            </div>
          </form>
    </ManagerShell>
  );
};

export default SettingsPage;
