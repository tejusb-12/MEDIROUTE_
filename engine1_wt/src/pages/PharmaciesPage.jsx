import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  Building2,
  Plus,
  MapPin,
  Clock,
  Phone,
  Mail,
  CheckCircle2,
  Edit,
  ShieldCheck,
  Package,
  Layers,
  ArrowRight,
} from 'lucide-react';
import { ManagerShell } from '../components/layout/ManagerShell';
import { PageHeader, SectionHeader } from '../components/layout/PageHeader';
import { StatusBadge } from '../components/common/StatusBadge';
import { PrimaryButton, SecondaryButton, IconButton } from '../components/common/PrimaryButton';
import { FormInput, SelectField } from '../components/forms/FormInput';
import { Modal, Drawer } from '../components/layout/Modal';
import { PharmacyMap } from '../components/maps/PharmacyMap';
import { useToast } from '../hooks/useToast';
import { DEV_PHARMACIES, DEV_WAREHOUSE } from '../fixtures/pharmaciesData';
import './pharmaciesPage.css';

export const PharmaciesPage = () => {
  const navigate = useNavigate();

  const [pharmacies, setPharmacies] = useState(DEV_PHARMACIES);
  const [selectedPharmacy, setSelectedPharmacy] = useState(pharmacies[0]);
  const [modalOpen, setModalOpen] = useState(false);
  const [editingPharmacy, setEditingPharmacy] = useState(null);
  const [drawerOpen, setDrawerOpen] = useState(false);
  const { toasts, showToast, dismissToast } = useToast();

  // Form Fields
  const [formName, setFormName] = useState('');
  const [formType, setFormType] = useState('Retail & Emergency Chemist');
  const [formAddress, setFormAddress] = useState('');
  const [formCity, setFormCity] = useState('Hubballi');
  const [formLat, setFormLat] = useState('15.3647');
  const [formLng, setFormLng] = useState('75.1240');
  const [formStart, setFormStart] = useState('09:00');
  const [formEnd, setFormEnd] = useState('12:00');
  const [formContact, setFormContact] = useState('');
  const [formPhone, setFormPhone] = useState('');
  const [formColdChain, setFormColdChain] = useState(true);

  const handleOpenAddModal = () => {
    setEditingPharmacy(null);
    setFormName('');
    setFormType('Retail & Emergency Chemist');
    setFormAddress('');
    setFormCity('Hubballi');
    setFormLat('15.3647');
    setFormLng('75.1240');
    setFormStart('09:00');
    setFormEnd('12:00');
    setFormContact('');
    setFormPhone('');
    setFormColdChain(true);
    setModalOpen(true);
  };

  const handleOpenEditModal = (pharmacy, e) => {
    if (e) e.stopPropagation();
    setEditingPharmacy(pharmacy);
    setFormName(pharmacy.name);
    setFormType(pharmacy.type);
    setFormAddress(pharmacy.address);
    setFormCity(pharmacy.city);
    setFormLat(pharmacy.coordinates.lat.toString());
    setFormLng(pharmacy.coordinates.lng.toString());
    setFormStart(pharmacy.deliveryWindowStart);
    setFormEnd(pharmacy.deliveryWindowEnd);
    setFormContact(pharmacy.contactPerson);
    setFormPhone(pharmacy.phone);
    setFormColdChain(pharmacy.coldStorageAvailable);
    setModalOpen(true);
  };

  const handleSavePharmacy = (e) => {
    e.preventDefault();
    if (!formName || !formAddress || !formContact) {
      showToast('Validation Error', 'Please complete all required fields.', 'warning');
      return;
    }

    const formattedWindow = `${formStart} - ${formEnd}`;
    const latNum = parseFloat(formLat) || 15.3647;
    const lngNum = parseFloat(formLng) || 75.1240;

    if (editingPharmacy) {
      setPharmacies((prev) =>
        prev.map((p) =>
          p.id === editingPharmacy.id
            ? {
                ...p,
                name: formName,
                type: formType,
                address: formAddress,
                city: formCity,
                coordinates: { lat: latNum, lng: lngNum },
                deliveryWindowStart: formStart,
                deliveryWindowEnd: formEnd,
                deliveryWindowFormatted: formattedWindow,
                contactPerson: formContact,
                phone: formPhone,
                coldStorageAvailable: formColdChain,
              }
            : p
        )
      );
      showToast('Pharmacy Updated', `${formName} records updated successfully.`, 'success');
    } else {
      const newPharmacy = {
        id: `PHARM-0${pharmacies.length + 1}`,
        name: formName,
        type: formType,
        address: formAddress,
        city: formCity,
        coordinates: { lat: latNum, lng: lngNum },
        deliveryWindowStart: formStart,
        deliveryWindowEnd: formEnd,
        deliveryWindowFormatted: formattedWindow,
        contactPerson: formContact,
        phone: formPhone,
        geocoded: true,
        verificationStatus: 'VERIFIED_GPS',
        activeOrdersCount: 0,
        coldStorageAvailable: formColdChain,
      };

      setPharmacies((prev) => [...prev, newPharmacy]);
      showToast('Pharmacy Registered', `${formName} added to Hubballi–Dharwad network.`, 'success');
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
            title="Partner Pharmacies Directory"
            subtitle="Manage authorized medical delivery destinations across Hubballi–Dharwad with strict delivery time windows and verified coordinates."
            badge={<StatusBadge status="success" label="5 Pharmacies Connected" />}
            breadcrumbs={[
              { label: 'Command Centre', href: '/manager' },
              { label: 'Pharmacies' },
            ]}
            actions={
              <PrimaryButton
                size="md"
                variant="cyan"
                icon={Plus}
                onClick={handleOpenAddModal}
              >
                Register Pharmacy
              </PrimaryButton>
            }
          />

          {/* TWO-COLUMN LAYOUT: PHARMACY LIST CARDS (LEFT) & INTERACTIVE MAP (RIGHT) */}
          <div className="mr-pharmacies-layout-grid mb-6">
            {/* PHARMACIES LIST */}
            <div className="mr-pharmacies-cards-column">
              <div className="mr-warehouse-summary-strip">
                <Building2 size={16} className="text-cyan" />
                <div>
                  <strong>All Deliveries Dispatched From: Hubballi Central Warehouse</strong>
                  <span>APMC Commercial Complex, Amargol (Equidistant Hub)</span>
                </div>
              </div>

              {pharmacies.map((pharmacy) => {
                const isSelected = selectedPharmacy?.id === pharmacy.id;

                return (
                  <motion.div
                    key={pharmacy.id}
                    layout
                    whileHover={{ y: -2 }}
                    onClick={() => setSelectedPharmacy(pharmacy)}
                    className={`telemetry-card mr-pharmacy-item-card ${isSelected ? 'selected-card' : ''}`}
                  >
                    <div className="flex items-start justify-between mb-2">
                      <div className="flex items-center gap-2">
                        <span className="mr-pharmacy-number-badge">{pharmacy.id}</span>
                        <div>
                          <h3 className="mr-pharmacy-card-title">{pharmacy.name}</h3>
                          <span className="mr-pharmacy-card-type">{pharmacy.type}</span>
                        </div>
                      </div>
                      <div className="flex items-center gap-2">
                        <span className={`mr-city-zone-pill ${pharmacy.city === 'Dharwad' ? 'zone-dharwad' : 'zone-hubballi'}`}>
                          {pharmacy.city}
                        </span>
                        <IconButton
                          icon={Edit}
                          label="Edit Pharmacy"
                          size="sm"
                          variant="ghost"
                          onClick={(e) => handleOpenEditModal(pharmacy, e)}
                        />
                      </div>
                    </div>

                    <p className="mr-pharmacy-card-address">{pharmacy.address}</p>

                    <div className="mr-pharmacy-card-meta-row">
                      <div className="meta-pill">
                        <Clock size={12} className="text-cyan" />
                        <span>Window: <strong>{pharmacy.deliveryWindowFormatted}</strong></span>
                      </div>
                      <div className="meta-pill">
                        <ShieldCheck size={12} className="text-success" />
                        <span>GPS: <strong>Verified</strong></span>
                      </div>
                      <div className="meta-pill">
                        <Package size={12} className="text-blue" />
                        <span>Active Orders: <strong>{pharmacy.activeOrdersCount}</strong></span>
                      </div>
                    </div>

                    <div className="flex items-center justify-between mt-3 pt-2" style={{ borderTop: '1px solid var(--border-color)' }}>
                      <span style={{ fontSize: '11px', color: 'var(--text-secondary)' }}>
                        Contact: {pharmacy.contactPerson} ({pharmacy.phone})
                      </span>
                      <SecondaryButton
                        size="sm"
                        variant="ghost"
                        onClick={(e) => {
                          e.stopPropagation();
                          setSelectedPharmacy(pharmacy);
                          setDrawerOpen(true);
                        }}
                      >
                        Inspect Details →
                      </SecondaryButton>
                    </div>
                  </motion.div>
                );
              })}
            </div>

            {/* MAP PREVIEW & COORDINATES INSPECTION (RIGHT) */}
            <div className="mr-pharmacies-map-column">
              <div className="telemetry-card mr-sticky-map-card">
                <div className="flex items-center justify-between mb-3">
                  <div>
                    <h4 style={{ fontSize: 'var(--mr-text-sm)', fontWeight: 'bold', color: 'var(--text-primary)' }}>
                      Geographic Verification & Transit Routes
                    </h4>
                    <span style={{ fontSize: '11px', color: 'var(--text-secondary)' }}>
                      Active Selected: <strong className="text-cyan">{selectedPharmacy?.name || 'All Pharmacies'}</strong>
                    </span>
                  </div>
                  <StatusBadge status="success" label="GPS Lat/Lng Locked" />
                </div>

                <PharmacyMap
                  height="380px"
                  selectedPharmacyId={selectedPharmacy?.id}
                  onSelectPharmacy={(p) => setSelectedPharmacy(p)}
                  showRoutes={true}
                />

                {selectedPharmacy && (
                  <div className="mr-map-selected-meta-box">
                    <div className="flex items-center justify-between mb-2">
                      <strong style={{ fontSize: '13px', color: 'var(--text-primary)' }}>{selectedPharmacy.name}</strong>
                      <span className="text-cyan" style={{ fontSize: '11.5px', fontFamily: 'var(--mr-font-mono)' }}>
                        {selectedPharmacy.coordinates.lat}° N, {selectedPharmacy.coordinates.lng}° E
                      </span>
                    </div>
                    <p style={{ fontSize: '12px', color: 'var(--text-secondary)', marginBottom: '8px' }}>
                      {selectedPharmacy.address}
                    </p>
                    <div className="flex items-center gap-2">
                      <PrimaryButton
                        size="sm"
                        variant="cyan"
                        onClick={() => navigate('/manager/orders')}
                      >
                        View Orders For This Pharmacy
                      </PrimaryButton>
                      <SecondaryButton
                        size="sm"
                        variant="outline"
                        onClick={(e) => handleOpenEditModal(selectedPharmacy, e)}
                      >
                        Edit Information
                      </SecondaryButton>
                    </div>
                  </div>
                )}
              </div>
            </div>
          </div>
      {/* ADD / EDIT PHARMACY MODAL */}
      <Modal
        isOpen={modalOpen}
        onClose={() => setModalOpen(false)}
        title={editingPharmacy ? `Edit: ${editingPharmacy.name}` : 'Register New Partner Pharmacy'}
        subtitle="Ensure address and delivery time windows match local operational capabilities"
        maxWidth="580px"
        footer={
          <>
            <SecondaryButton onClick={() => setModalOpen(false)}>Cancel</SecondaryButton>
            <PrimaryButton variant="cyan" onClick={handleSavePharmacy}>
              {editingPharmacy ? 'Save Changes' : 'Register Pharmacy'}
            </PrimaryButton>
          </>
        }
      >
        <form onSubmit={handleSavePharmacy} className="mr-pharmacy-form">
          <FormInput
            label="Pharmacy Name"
            placeholder="e.g. City Health Medicos"
            value={formName}
            onChange={(e) => setFormName(e.target.value)}
            required
          />

          <div className="grid-cols-2">
            <SelectField
              label="Facility Type"
              value={formType}
              onChange={(e) => setFormType(e.target.value)}
              options={[
                { value: 'Hospital Campus Pharmacy', label: 'Hospital Campus Pharmacy' },
                { value: 'Retail & Emergency Chemist', label: 'Retail & Emergency Chemist' },
                { value: 'Commercial Wholesale & Retail', label: 'Commercial Wholesale & Retail' },
                { value: 'District Distribution Chemist', label: 'District Distribution Chemist' },
              ]}
            />
            <SelectField
              label="City Territory"
              value={formCity}
              onChange={(e) => setFormCity(e.target.value)}
              options={[
                { value: 'Hubballi', label: 'Hubballi City' },
                { value: 'Dharwad', label: 'Dharwad City' },
              ]}
            />
          </div>

          <FormInput
            label="Full Physical Address"
            placeholder="Street address, building, landmark..."
            value={formAddress}
            onChange={(e) => setFormAddress(e.target.value)}
            required
          />

          <div className="grid-cols-2">
            <FormInput
              label="Latitude (GPS)"
              type="text"
              placeholder="15.3715"
              value={formLat}
              onChange={(e) => setFormLat(e.target.value)}
              hint="Verified for Hubballi–Dharwad"
              required
            />
            <FormInput
              label="Longitude (GPS)"
              type="text"
              placeholder="75.1235"
              value={formLng}
              onChange={(e) => setFormLng(e.target.value)}
              hint="Verified for Hubballi–Dharwad"
              required
            />
          </div>

          <div className="grid-cols-2">
            <FormInput
              label="Delivery Window Start"
              type="time"
              value={formStart}
              onChange={(e) => setFormStart(e.target.value)}
              required
            />
            <FormInput
              label="Delivery Window End"
              type="time"
              value={formEnd}
              onChange={(e) => setFormEnd(e.target.value)}
              required
            />
          </div>

          <div className="grid-cols-2">
            <FormInput
              label="Pharmacist In-Charge"
              placeholder="Dr. / Mr. Name"
              value={formContact}
              onChange={(e) => setFormContact(e.target.value)}
              required
            />
            <FormInput
              label="Contact Phone"
              placeholder="+91 836 222..."
              value={formPhone}
              onChange={(e) => setFormPhone(e.target.value)}
              required
            />
          </div>
        </form>
      </Modal>

      {/* DETAILS DRAWER */}
      <Drawer
        isOpen={drawerOpen}
        onClose={() => setDrawerOpen(false)}
        title={selectedPharmacy?.name || 'Pharmacy Details'}
        subtitle={`${selectedPharmacy?.city || ''} Partner Facility`}
        footer={
          <PrimaryButton fullWidth variant="cyan" onClick={() => setDrawerOpen(false)}>
            Close Inspection Drawer
          </PrimaryButton>
        }
      >
        {selectedPharmacy && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--mr-space-4)' }}>
            <div className="flex items-center justify-between">
              <span className={`mr-city-zone-pill ${selectedPharmacy.city === 'Dharwad' ? 'zone-dharwad' : 'zone-hubballi'}`}>
                {selectedPharmacy.city} Zone
              </span>
              <StatusBadge status="success" label="VERIFIED GPS" />
            </div>

            <div style={{ padding: '12px', background: 'var(--bg-surface-secondary)', borderRadius: '8px' }}>
              <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>FACILITY ADDRESS:</span>
              <p style={{ fontSize: '13px', color: 'var(--text-primary)', marginTop: '2px' }}>{selectedPharmacy.address}</p>
            </div>

            <div className="grid-cols-2">
              <div style={{ padding: '10px', background: 'var(--bg-surface-secondary)', borderRadius: '8px' }}>
                <span style={{ fontSize: '10.5px', color: 'var(--text-muted)' }}>DELIVERY WINDOW:</span>
                <p style={{ fontSize: '12.5px', color: 'var(--mr-cyan)', fontWeight: 'bold' }}>{selectedPharmacy.deliveryWindowFormatted}</p>
              </div>
              <div style={{ padding: '10px', background: 'var(--bg-surface-secondary)', borderRadius: '8px' }}>
                <span style={{ fontSize: '10.5px', color: 'var(--text-muted)' }}>ACTIVE ORDERS:</span>
                <p style={{ fontSize: '12.5px', color: 'var(--mr-status-success)', fontWeight: 'bold' }}>{selectedPharmacy.activeOrdersCount} Consignments</p>
              </div>
            </div>

            <div style={{ padding: '12px', background: 'var(--bg-surface-secondary)', borderRadius: '8px' }}>
              <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>PHARMACIST CONTACT:</span>
              <p style={{ fontSize: '13px', color: 'var(--text-primary)', fontWeight: 'bold' }}>{selectedPharmacy.contactPerson}</p>
              <span style={{ fontSize: '12px', color: 'var(--mr-cyan)' }}>{selectedPharmacy.phone}</span>
            </div>

            <div style={{ padding: '12px', background: 'var(--bg-surface-secondary)', borderRadius: '8px' }}>
              <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>COLD-CHAIN CAPABILITY:</span>
              <p style={{ fontSize: '12.5px', color: selectedPharmacy.coldStorageAvailable ? 'var(--mr-status-success)' : 'var(--text-muted)', fontWeight: 'bold' }}>
                {selectedPharmacy.coldStorageAvailable ? '✓ 2°C - 8°C Certified Refrigeration Available' : 'Standard Temperature Only'}
              </p>
            </div>
          </div>
        )}
      </Drawer>
    </ManagerShell>
  );
};

export default PharmaciesPage;
