import React, { useState, useMemo, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Package,
  Plus,
  Search,
  Filter,
  Trash2,
  Edit,
  Eye,
  CheckCircle2,
  Clock,
  Building2,
  Truck,
  AlertTriangle,
  Layers,
  Sparkles,
  X,
} from 'lucide-react';
import { ManagerShell } from '../components/layout/ManagerShell';
import { PageHeader, SectionHeader } from '../components/layout/PageHeader';
import { SearchBar } from '../components/forms/SearchBar';
import { FormInput, SelectField } from '../components/forms/FormInput';
import { DataTable } from '../components/layout/DataTable';
import { StatusBadge } from '../components/common/StatusBadge';
import { PrimaryButton, SecondaryButton, IconButton } from '../components/common/PrimaryButton';
import { Modal, Drawer } from '../components/layout/Modal';
import { ConfirmationDialog } from '../components/common/ConfirmationDialog';
import { useToast } from '../hooks/useToast';
import {
  calculateConsignmentWeightKg,
  normalizeOrderRecord,
  validateOrderForm,
} from '../utils/logisticsFormatters';
import { ordersService } from '../services';
import { DEV_ORDERS } from '../fixtures/ordersData';
import { DEV_PHARMACIES } from '../fixtures/pharmaciesData';
import './ordersPage.css';

export const OrdersPage = () => {
  const navigate = useNavigate();

  const [orders, setOrders] = useState(DEV_ORDERS);
  const [searchQuery, setSearchQuery] = useState('');
  const [statusFilter, setStatusFilter] = useState('ALL');
  const [pharmacyFilter, setPharmacyFilter] = useState('ALL');
  const [priorityFilter, setPriorityFilter] = useState('ALL');

  const [orderModalOpen, setOrderModalOpen] = useState(false);
  const [editingOrder, setEditingOrder] = useState(null);
  const [detailsDrawerOpen, setDetailsDrawerOpen] = useState(false);
  const [inspectOrder, setInspectOrder] = useState(null);
  const [cancelDialogOpen, setCancelDialogOpen] = useState(false);
  const [orderToCancel, setOrderToCancel] = useState(null);
  const { toasts, showToast, dismissToast } = useToast();

  // Form State for Add / Edit Order
  const [formPharmacyId, setFormPharmacyId] = useState(DEV_PHARMACIES[0].id);
  const [formTimeStart, setFormTimeStart] = useState('09:00');
  const [formTimeEnd, setFormTimeEnd] = useState('11:30');
  const [formPriority, setFormPriority] = useState('STANDARD');
  const [formNotes, setFormNotes] = useState('');
  const [formItems, setFormItems] = useState([
    { id: 'item-1', name: 'Paracetamol 650mg Cartons', quantity: 50, unitWeightKg: 0.3 },
  ]);
  const [formErrors, setFormErrors] = useState({});

  const fetchLiveOrders = useCallback(async () => {
    try {
      const resp = await ordersService.listOrders();
      if (resp?.orders?.length > 0) {
        setOrders(resp.orders.map(normalizeOrderRecord));
      }
    } catch {
      // Keep fixture data if backend is offline.
    }
  }, []);

  useEffect(() => {
    fetchLiveOrders();
  }, [fetchLiveOrders]);

  // Filtered orders list
  const filteredOrders = useMemo(() => {
    const query = searchQuery.toLowerCase();
    return orders.filter((o) => {
      const matchesSearch =
        o.id.toLowerCase().includes(query) ||
        o.pharmacyName.toLowerCase().includes(query) ||
        o.items?.some((i) => i.name.toLowerCase().includes(query));

      const matchesStatus = statusFilter === 'ALL' || o.status === statusFilter;
      const matchesPharmacy = pharmacyFilter === 'ALL' || o.pharmacyId === pharmacyFilter;
      const matchesPriority = priorityFilter === 'ALL' || o.priority === priorityFilter;

      return matchesSearch && matchesStatus && matchesPharmacy && matchesPriority;
    });
  }, [orders, searchQuery, statusFilter, pharmacyFilter, priorityFilter]);

  const computedTotalWeight = useMemo(() => calculateConsignmentWeightKg(formItems), [formItems]);

  const handleOpenAddModal = () => {
    setEditingOrder(null);
    setFormPharmacyId(DEV_PHARMACIES[0].id);
    setFormTimeStart('09:00');
    setFormTimeEnd('11:30');
    setFormPriority('STANDARD');
    setFormNotes('');
    setFormItems([{ id: `item-${Date.now()}`, name: '', quantity: 10, unitWeightKg: 0.5 }]);
    setFormErrors({});
    setOrderModalOpen(true);
  };

  const handleOpenEditModal = (order) => {
    setEditingOrder(order);
    setFormPharmacyId(order.pharmacyId);
    setFormTimeStart(order.timeWindowStart || '09:00');
    setFormTimeEnd(order.timeWindowEnd || '12:00');
    setFormPriority(order.priority || 'STANDARD');
    setFormNotes(order.notes || '');
    setFormItems(
      order.items?.length > 0
        ? order.items.map((it) => ({ ...it }))
        : [{ id: `item-${Date.now()}`, name: 'Medicine Item', quantity: 10, unitWeightKg: 0.5 }]
    );
    setFormErrors({});
    setOrderModalOpen(true);
  };

  const handleAddItemRow = () => {
    setFormItems((prev) => [
      ...prev,
      { id: `item-${Date.now()}`, name: '', quantity: 10, unitWeightKg: 0.2 },
    ]);
  };

  const handleRemoveItemRow = (idx) => {
    if (formItems.length === 1) {
      showToast('Validation', 'Order must contain at least one medicine item.', 'warning');
      return;
    }
    setFormItems((prev) => prev.filter((_, i) => i !== idx));
  };

  const handleItemChange = (idx, field, val) => {
    setFormItems((prev) => {
      const updated = [...prev];
      updated[idx] = { ...updated[idx], [field]: val };
      return updated;
    });
  };

  const handleSaveOrder = (e) => {
    e.preventDefault();
    const errors = validateOrderForm(formPharmacyId, formItems);
    if (Object.keys(errors).length > 0) {
      setFormErrors(errors);
      return;
    }

    const targetPharm = DEV_PHARMACIES.find((p) => p.id === formPharmacyId) || DEV_PHARMACIES[0];
    const formattedWindow = `${formTimeStart} - ${formTimeEnd}`;

    const itemsWithTotals = formItems.map((it) => ({
      ...it,
      totalWeightKg: (parseFloat(it.quantity) || 1) * (parseFloat(it.unitWeightKg) || 0.1),
    }));

    if (editingOrder) {
      // Edit existing order
      setOrders((prev) =>
        prev.map((o) =>
          o.id === editingOrder.id
            ? {
                ...o,
                pharmacyId: targetPharm.id,
                pharmacyName: targetPharm.name,
                city: targetPharm.city,
                priority: formPriority,
                timeWindowStart: formTimeStart,
                timeWindowEnd: formTimeEnd,
                timeWindowFormatted: formattedWindow,
                notes: formNotes,
                items: itemsWithTotals,
                totalWeightKg: computedTotalWeight,
              }
            : o
        )
      );
      showToast('Order Updated', `Order #${editingOrder.id} successfully updated.`, 'success');
    } else {
      // Create new order
      const newId = `MR-${100 + orders.length + 1}`;
      const newOrder = {
        id: newId,
        orderNumber: `ORD-2026-${100 + orders.length + 1}`,
        pharmacyId: targetPharm.id,
        pharmacyName: targetPharm.name,
        city: targetPharm.city,
        priority: formPriority,
        status: 'PENDING',
        assignedVehicleId: null,
        assignedVehicleName: null,
        assignedDriverId: null,
        assignedDriverName: null,
        timeWindowStart: formTimeStart,
        timeWindowEnd: formTimeEnd,
        timeWindowFormatted: formattedWindow,
        eta: 'Awaiting Next Re-plan',
        deliveredAt: null,
        items: itemsWithTotals,
        totalWeightKg: computedTotalWeight,
        notes: formNotes,
      };

      setOrders((prev) => [newOrder, ...prev]);
      showToast('Order Created', `Order #${newId} created for ${targetPharm.name}.`, 'success');

      // Sync with real Engine 3 (DBMS)
      ordersService.createOrder({
        pharmacy_id: targetPharm.id,
        delivery_window_start: formTimeStart,
        delivery_window_end: formTimeEnd,
        priority: formPriority,
        notes: formNotes,
        items: formItems.map((it) => ({
          medicine_name: it.name,
          quantity: parseInt(it.quantity, 10) || 1,
          unit_weight_kg: parseFloat(it.unitWeightKg) || 0.1,
        })),
      }).then(() => fetchLiveOrders()).catch((e) => console.warn('DBMS order sync notice:', e.message));
    }

    setOrderModalOpen(false);
  };

  const handleOpenCancelDialog = (order) => {
    setOrderToCancel(order);
    setCancelDialogOpen(true);
  };

  const handleConfirmCancelOrder = () => {
    if (!orderToCancel) return;
    setOrders((prev) => prev.filter((o) => o.id !== orderToCancel.id));
    showToast('Order Cancelled', `Order #${orderToCancel.id} has been removed from dispatch queues.`, 'warning');

    // Attempt backend delete
    ordersService.deleteOrder(orderToCancel.id)
      .catch((e) => console.warn('DBMS delete sync notice:', e.message));

    setCancelDialogOpen(false);
    setDetailsDrawerOpen(false);
    setOrderToCancel(null);
  };

  const columns = [
    { key: 'id', header: 'Order Ref', width: '90px', sortable: true },
    { key: 'pharmacyName', header: 'Destination Pharmacy', sortable: true },
    {
      key: 'city',
      header: 'City Zone',
      width: '100px',
      sortable: true,
      render: (val) => (
        <span className={`mr-city-zone-pill ${val === 'Dharwad' ? 'zone-dharwad' : 'zone-hubballi'}`}>
          {val}
        </span>
      ),
    },
    {
      key: 'totalWeightKg',
      header: 'Total Demand',
      width: '110px',
      sortable: true,
      render: (val) => `${val.toFixed(1)} kg`,
    },
    { key: 'timeWindowFormatted', header: 'Delivery Window', sortable: true },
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
    {
      key: 'actions',
      header: 'Actions',
      width: '110px',
      render: (_, row) => (
        <div className="flex items-center gap-1" onClick={(e) => e.stopPropagation()}>
          <IconButton
            icon={Eye}
            label="Inspect Details"
            size="sm"
            variant="ghost"
            onClick={() => {
              setInspectOrder(row);
              setDetailsDrawerOpen(true);
            }}
          />
          <IconButton
            icon={Edit}
            label="Edit Order"
            size="sm"
            variant="ghost"
            onClick={() => handleOpenEditModal(row)}
          />
          <IconButton
            icon={Trash2}
            label="Cancel Order"
            size="sm"
            variant="ghost"
            onClick={() => handleOpenCancelDialog(row)}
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
      onOpenNewOrder={handleOpenAddModal}
    >
      <PageHeader
            title="Medicine Orders Management"
            subtitle="Ingest, prioritize, and supervise pharmaceutical shipments from Hubballi Central Warehouse to partner pharmacies."
            badge={<StatusBadge status="info" label={`${orders.length} Total Orders`} />}
            breadcrumbs={[
              { label: 'Command Centre', href: '/manager' },
              { label: 'Orders' },
            ]}
            actions={
              <PrimaryButton
                size="md"
                variant="cyan"
                icon={Plus}
                onClick={handleOpenAddModal}
              >
                Add Medicine Order
              </PrimaryButton>
            }
          />

          {/* SEARCH & FILTERS BAR */}
          <div className="telemetry-card mb-6 mr-orders-filters-bar">
            <div className="mr-filter-search-box">
              <SearchBar
                value={searchQuery}
                onChange={setSearchQuery}
                placeholder="Search by order ID, pharmacy, or medicine name..."
              />
            </div>

            <div className="mr-filter-selects-row">
              <div className="filter-item">
                <span className="filter-label">STATUS:</span>
                <select
                  value={statusFilter}
                  onChange={(e) => setStatusFilter(e.target.value)}
                  className="mr-filter-select"
                >
                  <option value="ALL">All Statuses</option>
                  <option value="PENDING">Pending (Unassigned)</option>
                  <option value="SCHEDULED">Scheduled</option>
                  <option value="IN_TRANSIT">In Transit</option>
                  <option value="DELIVERED">Delivered</option>
                </select>
              </div>

              <div className="filter-item">
                <span className="filter-label">PHARMACY:</span>
                <select
                  value={pharmacyFilter}
                  onChange={(e) => setPharmacyFilter(e.target.value)}
                  className="mr-filter-select"
                >
                  <option value="ALL">All Pharmacies (5)</option>
                  {DEV_PHARMACIES.map((p) => (
                    <option key={p.id} value={p.id}>{p.name} ({p.city})</option>
                  ))}
                </select>
              </div>

              <div className="filter-item">
                <span className="filter-label">PRIORITY:</span>
                <select
                  value={priorityFilter}
                  onChange={(e) => setPriorityFilter(e.target.value)}
                  className="mr-filter-select"
                >
                  <option value="ALL">All Priorities</option>
                  <option value="URGENT_COLD_CHAIN">Urgent Cold-Chain</option>
                  <option value="HIGH">High Priority</option>
                  <option value="STANDARD">Standard</option>
                </select>
              </div>

              {(searchQuery || statusFilter !== 'ALL' || pharmacyFilter !== 'ALL' || priorityFilter !== 'ALL') && (
                <button
                  type="button"
                  className="mr-clear-filters-btn"
                  onClick={() => {
                    setSearchQuery('');
                    setStatusFilter('ALL');
                    setPharmacyFilter('ALL');
                    setPriorityFilter('ALL');
                  }}
                >
                  Reset
                </button>
              )}
            </div>
          </div>

          {/* ORDERS DATA TABLE */}
          <div className="mb-6">
            <DataTable
              columns={columns}
              data={filteredOrders}
              keyField="id"
              emptyTitle="No Orders Matching Criteria"
              emptyDescription="Adjust your search filters or add a new medicine delivery order."
              onRowClick={(row) => {
                setInspectOrder(row);
                setDetailsDrawerOpen(true);
              }}
            />
          </div>
      {/* ADD / EDIT ORDER MODAL (WITH MULTI-ITEM MEDICINE REPEATER) */}
      <Modal
        isOpen={orderModalOpen}
        onClose={() => setOrderModalOpen(false)}
        title={editingOrder ? `Edit Order #${editingOrder.id}` : 'Create New Medicine Delivery Order'}
        subtitle="Specify destination pharmacy, time windows, and pharmaceutical item demands"
        maxWidth="640px"
        footer={
          <>
            <SecondaryButton onClick={() => setOrderModalOpen(false)}>
              Cancel
            </SecondaryButton>
            <PrimaryButton
              variant="cyan"
              onClick={handleSaveOrder}
            >
              {editingOrder ? 'Save Changes' : 'Confirm & Register Order'}
            </PrimaryButton>
          </>
        }
      >
        <form onSubmit={handleSaveOrder} className="mr-order-form">
          {formErrors.pharmacy && <p className="mr-input-error">{formErrors.pharmacy}</p>}
          {formErrors.items && <p className="mr-input-error">{formErrors.items}</p>}

          <SelectField
            label="Destination Pharmacy (Hubballi–Dharwad)"
            value={formPharmacyId}
            onChange={(e) => setFormPharmacyId(e.target.value)}
            options={DEV_PHARMACIES.map((p) => ({
              value: p.id,
              label: `${p.name} — ${p.city} (${p.deliveryWindowFormatted})`,
            }))}
            required
          />

          <div className="grid-cols-2">
            <FormInput
              label="Delivery Window Start"
              type="time"
              value={formTimeStart}
              onChange={(e) => setFormTimeStart(e.target.value)}
              required
            />
            <FormInput
              label="Delivery Window End"
              type="time"
              value={formTimeEnd}
              onChange={(e) => setFormTimeEnd(e.target.value)}
              required
            />
          </div>

          <SelectField
            label="Order Priority & Handling"
            value={formPriority}
            onChange={(e) => setFormPriority(e.target.value)}
            options={[
              { value: 'STANDARD', label: 'Standard Delivery' },
              { value: 'HIGH', label: 'High Priority (Expedited)' },
              { value: 'URGENT_COLD_CHAIN', label: 'Urgent Cold-Chain (2°C - 8°C Monitored)' },
            ]}
          />

          {/* MULTI-ITEM MEDICINE REPEATER */}
          <div className="mr-items-repeater-section">
            <div className="flex items-center justify-between mb-2">
              <span className="mr-repeater-title">MEDICINE DEMAND ITEMS:</span>
              <button
                type="button"
                className="mr-add-item-btn"
                onClick={handleAddItemRow}
              >
                <Plus size={13} /> Add Medicine
              </button>
            </div>

            <div className="mr-items-list-container">
              {formItems.map((item, idx) => (
                <div key={item.id || idx} className="mr-item-row">
                  <div style={{ flex: 2 }}>
                    <FormInput
                      placeholder="Medicine name (e.g. Insulin 100IU)"
                      value={item.name}
                      onChange={(e) => handleItemChange(idx, 'name', e.target.value)}
                      required
                    />
                  </div>
                  <div style={{ flex: 1 }}>
                    <FormInput
                      type="number"
                      placeholder="Qty"
                      value={item.quantity}
                      min="1"
                      onChange={(e) => handleItemChange(idx, 'quantity', e.target.value)}
                      required
                    />
                  </div>
                  <div style={{ flex: 1 }}>
                    <FormInput
                      type="number"
                      step="0.1"
                      placeholder="Unit kg"
                      value={item.unitWeightKg}
                      min="0.05"
                      onChange={(e) => handleItemChange(idx, 'unitWeightKg', e.target.value)}
                      required
                    />
                  </div>
                  <button
                    type="button"
                    className="mr-remove-item-btn"
                    onClick={() => handleRemoveItemRow(idx)}
                    aria-label="Remove item"
                  >
                    <X size={15} />
                  </button>
                </div>
              ))}
            </div>

            {/* DYNAMIC COMPUTED WEIGHT SUMMARY */}
            <div className="mr-computed-weight-bar">
              <span>Aggregated Payload Weight:</span>
              <strong>{computedTotalWeight.toFixed(1)} kg</strong>
            </div>
          </div>

          <FormInput
            label="Special Delivery Notes / Instructions"
            placeholder="e.g. ICU emergency handover, gate entrance on Subhas Rd..."
            value={formNotes}
            onChange={(e) => setFormNotes(e.target.value)}
          />
        </form>
      </Modal>

      {/* ORDER DETAILS SLIDE-OVER PANEL / DRAWER */}
      <Drawer
        isOpen={detailsDrawerOpen}
        onClose={() => setDetailsDrawerOpen(false)}
        title={inspectOrder ? `Order: ${inspectOrder.id}` : 'Order Inspection'}
        subtitle={inspectOrder ? inspectOrder.pharmacyName : ''}
        footer={
          <div className="flex gap-2 w-full">
            <SecondaryButton
              fullWidth
              variant="outline"
              icon={Edit}
              onClick={() => {
                setDetailsDrawerOpen(false);
                handleOpenEditModal(inspectOrder);
              }}
            >
              Edit Order
            </SecondaryButton>
            <PrimaryButton
              fullWidth
              variant="cyan"
              onClick={() => setDetailsDrawerOpen(false)}
            >
              Close Drawer
            </PrimaryButton>
          </div>
        }
      >
        {inspectOrder && (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--mr-space-4)' }}>
            <div className="flex items-center justify-between">
              <span className={`mr-priority-tag priority-${inspectOrder.priority.toLowerCase()}`}>
                {inspectOrder.priority.replace('_', ' ')}
              </span>
              <StatusBadge status={inspectOrder.status} pulse={inspectOrder.status === 'IN_TRANSIT'} />
            </div>

            <div style={{ padding: '12px', background: 'var(--bg-surface-secondary)', borderRadius: '8px' }}>
              <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>PHARMACY RECIPIENT:</span>
              <strong style={{ fontSize: '14px', color: 'var(--text-primary)', display: 'block', marginTop: '2px' }}>
                {inspectOrder.pharmacyName}
              </strong>
              <span style={{ fontSize: '12px', color: 'var(--text-secondary)' }}>Zone: {inspectOrder.city} • Window: {inspectOrder.timeWindowFormatted}</span>
            </div>

            <div style={{ padding: '12px', background: 'var(--bg-surface-secondary)', borderRadius: '8px' }}>
              <span style={{ fontSize: '11px', color: 'var(--mr-cyan)', fontWeight: 'bold', display: 'block', marginBottom: '6px' }}>
                MEDICINE ITEMS BREAKDOWN:
              </span>
              {inspectOrder.items?.map((it) => (
                <div key={it.id} style={{ display: 'flex', justifyContent: 'space-between', fontSize: '12.5px', marginBottom: '4px' }}>
                  <span style={{ color: 'var(--text-primary)' }}>• {it.name} (x{it.quantity})</span>
                  <span style={{ color: 'var(--text-secondary)' }}>{it.totalWeightKg} kg</span>
                </div>
              ))}
              <div style={{ borderTop: '1px solid var(--border-color)', marginTop: '8px', paddingTop: '6px', display: 'flex', justifyContent: 'space-between', fontWeight: 'bold' }}>
                <span style={{ color: 'var(--text-primary)' }}>Calculated Total Weight:</span>
                <span style={{ color: 'var(--mr-cyan)' }}>{inspectOrder.totalWeightKg.toFixed(1)} kg</span>
              </div>
            </div>

            <div style={{ padding: '12px', background: 'var(--bg-surface-secondary)', borderRadius: '8px' }}>
              <span style={{ fontSize: '11px', color: 'var(--text-muted)' }}>ASSIGNED VEHICLE & DRIVER:</span>
              <p style={{ fontSize: '13px', color: 'var(--text-primary)', fontWeight: 'bold', marginTop: '2px' }}>
                {inspectOrder.assignedVehicleName || 'Pending Next DAA Schedule Generation'}
              </p>
              {inspectOrder.assignedDriverName && (
                <span style={{ fontSize: '12px', color: 'var(--text-secondary)' }}>
                  Driver: {inspectOrder.assignedDriverName}
                </span>
              )}
            </div>

            {inspectOrder.notes && (
              <p style={{ fontSize: '12px', color: 'var(--text-muted)', fontStyle: 'italic' }}>
                Instructions: {inspectOrder.notes}
              </p>
            )}

            <div style={{ paddingTop: '12px', borderTop: '1px solid var(--border-color)' }}>
              <SecondaryButton
                fullWidth
                variant="ghost"
                icon={Trash2}
                onClick={() => handleOpenCancelDialog(inspectOrder)}
                style={{ color: 'var(--mr-status-error)' }}
              >
                Cancel and Remove This Order
              </SecondaryButton>
            </div>
          </div>
        )}
      </Drawer>

      {/* CANCEL ORDER CONFIRMATION DIALOG */}
      <ConfirmationDialog
        isOpen={cancelDialogOpen}
        title="Confirm Order Cancellation?"
        description={`Are you sure you want to cancel order #${orderToCancel?.id} for ${orderToCancel?.pharmacyName}? This action will remove it from future route optimization.`}
        confirmLabel="Yes, Cancel Order"
        confirmVariant="danger"
        onConfirm={handleConfirmCancelOrder}
        onCancel={() => setCancelDialogOpen(false)}
      />
    </ManagerShell>
  );
};

export default OrdersPage;
