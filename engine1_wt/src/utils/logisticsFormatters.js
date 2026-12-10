/**
 * Shared domain transformations, validation checks, and status mappers for Engine 1 (WT).
 * Keeps UI pages focused on presentation while keeping business formatting consistent.
 */

const hhmm = (val, fallback) => (val ? String(val).slice(0, 5) : fallback);

/** Normalizes a backend MySQL order row into the shape expected by OrdersPage UI. */
export function normalizeOrderRecord(apiOrder) {
  const start = hhmm(apiOrder.delivery_window_start, '09:00');
  const end = hhmm(apiOrder.delivery_window_end, '17:00');

  return {
    id: apiOrder.order_id,
    pharmacyId: apiOrder.pharmacy_id,
    pharmacyName: apiOrder.pharmacy_name,
    pharmacyAddress: apiOrder.pharmacy_address,
    totalWeightKg: Number(apiOrder.total_weight_kg),
    status: apiOrder.status,
    priority: apiOrder.priority,
    timeWindowStart: start,
    timeWindowEnd: end,
    timeWindowFormatted: `${start} - ${end}`,
    notes: apiOrder.notes || '',
    items: Array.isArray(apiOrder.items)
      ? apiOrder.items.map((it) => ({
          id: it.item_id,
          name: it.medicine_name,
          quantity: it.quantity,
          unitWeightKg: Number(it.unit_weight_kg),
        }))
      : [],
  };
}

/** Computes aggregate consignment weight (kg) from line-item quantities and unit weights. */
export function calculateConsignmentWeightKg(items = []) {
  return items.reduce((sum, item) => {
    const qty = parseFloat(item.quantity) || 0;
    const unitKg = parseFloat(item.unitWeightKg) || 0;
    return sum + qty * unitKg;
  }, 0);
}

/** Validates order entry form fields before persisting locally or via FastAPI. */
export function validateOrderForm(pharmacyId, items = []) {
  const errors = {};
  if (!pharmacyId) {
    errors.pharmacy = 'Please select a destination pharmacy.';
  }
  if (items.length === 0 || items.some((item) => !String(item.name || '').trim())) {
    errors.items = 'All medicine items must have a valid description/name.';
  }
  return errors;
}

/** Formats solver execution outcome into toast copy and notification intent. */
export function resolveSolverOutcome(resp, isReplan = false) {
  if (resp.status === 'FEASIBLE') {
    return {
      toastType: 'success',
      toastTitle: isReplan ? 'Dynamic Replan Applied' : 'Schedule Dispatched',
      notifTitle: isReplan ? 'Schedule Replanned Successfully' : 'Schedule Dispatched to Drivers',
      logLine: `[SUCCESS] ${isReplan ? 'Replan' : 'Atomic transaction'} committed: ${resp.routes?.length || 0} routes, ${resp.assigned_orders_count || 0} orders scheduled.`,
    };
  }

  if (resp.status === 'ERROR') {
    return {
      toastType: 'error',
      toastTitle: 'Data Integrity Error',
      notifTitle: null,
      logLine: '[SAFETY_LOCK] Infeasibility or defect detected. Previous schedule preserved in DBMS.',
    };
  }

  return {
    toastType: 'warning',
    toastTitle: isReplan ? 'Replanning Infeasible' : 'Constraint Infeasible',
    notifTitle: null,
    logLine: '[SAFETY_LOCK] Infeasibility detected: previous valid schedule preserved in DBMS.',
  };
}

/** Derives progress metrics and active next stop for the Driver Field App. */
export function summarizeStopProgress(stops = []) {
  const completedCount = stops.filter((s) => s.delivery_status === 'DELIVERED').length;
  const totalCount = stops.length;
  const remainingCount = totalCount - completedCount;
  const progressPercent = totalCount > 0 ? Math.round((completedCount / totalCount) * 100) : 0;
  const nextPendingStop = stops.find((s) => s.delivery_status !== 'DELIVERED') || null;

  return { completedCount, totalCount, remainingCount, progressPercent, nextPendingStop };
}

/** Filters notification feed by UI category tabs (`ALL`, `UNREAD`, `DELIVERIES`, `SCHEDULES`, `ALERTS`). */
export function filterNotificationsByCategory(items = [], category = 'ALL') {
  return items.filter((item) => {
    const title = (item.title || '').toLowerCase();
    switch (category) {
      case 'UNREAD':
        return !item.read;
      case 'DELIVERIES':
        return title.includes('delivery') || title.includes('handover');
      case 'SCHEDULES':
        return title.includes('schedule') || title.includes('route');
      case 'ALERTS':
        return (
          item.type === 'warning' ||
          item.type === 'error' ||
          title.includes('failed') ||
          title.includes('unavailable')
        );
      default:
        return true;
    }
  });
}

/** Computes summary counters and completion rate for DeliveryMonitoringPage. */
export function computeDeliveryProgressSummary(data = {}) {
  const assigned = data.assigned_deliveries || 0;
  const completed = data.completed_deliveries || 0;
  const pending = data.pending_deliveries || 0;
  const total = data.total_orders || assigned + completed + pending;
  const activePool = assigned + completed;
  const completionRate = activePool > 0 ? Math.round((completed / activePool) * 100) : 0;

  return { assigned, completed, pending, total, completionRate };
}
