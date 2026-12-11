# MEDIROUTE — Phase 7: Complete Scheduling Intelligence Workflow
**The Signature Intelligence & Operational Command Center of MediRoute**

---

## 1. Executive Summary & Architectural Integrity

The **Scheduling Intelligence Workflow** represents the core operational capability of MediRoute, coordinating:
- **Engine 1 (WT):** High-density dark command center (`ScheduleGeneratorPage.jsx`), interactive 12-stage progress pipeline, 10 constraint telemetry cards, Leaflet route map with verified coordinates, and printable chronological dispatch timetable.
- **Engine 2 (DAA):** Google OR-Tools Capacitated Vehicle Routing Problem with Time Windows (CVRPTW) solver, enforcing 10 hard operational constraints, road travel distance matrices, and local PB Road / NH48 network fallback.
- **Engine 3 (DBMS):** MySQL 8.0 `mediroute_db`, ensuring single-transaction persistence on feasible schedules and automatic preservation of previous schedules upon constraint failure.
- **Integration Layer (FastAPI):** Stateless REST gateway executing real queries, DAA invocations, and live client feedback without inventing mock states.

---

## 2. 12-Stage Real Validation Pipeline

When the Manager clicks **"Generate Optimised Schedule"** (or runs validation preview), the backend executes 12 concrete stages in sequence:

| Stage # | Stage Name | Technical Action | Pass Condition |
| :--- | :--- | :--- | :--- |
| **Stage 1** | Loading Eligible Orders | Queries `orders` table for `PENDING` orders with total weight. | $\ge 1$ eligible order found. |
| **Stage 2** | Verifying Pharmacy Addresses | Validates that destination addresses are complete and present. | No empty addresses. |
| **Stage 3** | Checking Pharmacy Coordinates | Verifies latitude & longitude and `geocoded_verified = TRUE`. | Coordinates valid & verified; fails with `ERROR` if unverified. |
| **Stage 4** | Checking Driver Availability | Queries active drivers on duty (`is_available = TRUE`). | At least 1 active driver on shift. |
| **Stage 5** | Checking Driver Working Hours | Validates shift start/end and daily ceiling $\le 8.0\text{ hours}$. | Statutory shift duration valid. |
| **Stage 6** | Checking Vehicle Availability | Queries active vehicles in fleet ready for dispatch. | At least 1 available vehicle. |
| **Stage 7** | Checking Vehicle Capacities | Sums total fleet payload vs total order consignment demand. | Total capacity $\ge$ total order demand. |
| **Stage 8** | Building Road Distance & Time Matrices | Fetches road distances; falls back to verified ground truth on outage. | Valid matrix generated (warning on fallback). |
| **Stage 9** | Validating Pharmacy Time Windows | Checks earliest arrival vs hospital delivery windows ($[e_i, l_i]$). | Window feasible and non-overlapping. |
| **Stage 10**| Running DAA Optimiser | Invokes Google OR-Tools CVRPTW solver with 10 hard constraints. | Solver finds feasible vehicle node sequences. |
| **Stage 11**| Verifying Exactly-Once Assignments | Validates that each order is assigned to exactly one vehicle. | $\forall \text{order } o: \text{count}(o) = 1$. |
| **Stage 12**| Saving Successful Schedule | Persists routes, stops, and updates order states to `SCHEDULED`. | Single ACID MySQL transaction commit. |

---

## 3. The 10 Hard Operational Constraints

Engine 2 DAA enforces 10 mathematically verifiable hard constraints:

```mermaid
graph TD
    C1["1. Vehicle Capacity Constraint<br/>(Sum demand <= Vehicle Payload)"]
    C2["2. Driver Availability Constraint<br/>(Driver on active duty)"]
    C3["3. Driver Working Hours Constraint<br/>(Shift <= 8.0h cap)"]
    C4["4. Pharmacy Time Windows Constraint<br/>(Arrival in [e_i, l_i])"]
    C5["5. Vehicle Availability Constraint<br/>(Vehicle active and roadworthy)"]
    C6["6. Road Route Feasibility<br/>(All segments traversable)"]
    C7["7. Exactly-Once Assignment<br/>(Each order served exactly once)"]
    C8["8. One-Driver-One-Vehicle Invariant<br/>(1:1 active pairing)"]
    C9["9. Warehouse Start Invariant<br/>(All routes originate at Amargol)"]
    C10["10. Warehouse Return Invariant<br/>(All vehicles return to Amargol)"]
```

Each constraint provides:
- **Status:** `PASS`, `FAIL`, `WARNING`, or `NOT_VERIFIED`.
- **Constraint Name:** Human-readable operational title.
- **Operational Explanation:** Plain-English description of the logistical rule.
- **Affected Orders / Resources:** Direct entity tags (e.g., `ORD-001`, `DRV-02`, `VEH-01`).
- **Corrective Suggestion:** Actionable managerial recommendations to resolve violations.

---

## 4. Failure Intelligence: INFEASIBLE vs ERROR

MediRoute strictly distinguishes between mathematical/operational infeasibility and technical system errors:

### A. Mathematical Infeasibility (`CONSTRAINT_INFEASIBLE`)
- **Cause:** Demands exceed vehicle payload, driver shift times exceed 8 hours, impossible delivery time windows, or insufficient fleet capacity.
- **Action:** DAA halts optimization gracefully before database write.
- **Safety Lock:** **Previous valid schedule is 100% preserved in MySQL.**
- **Manager Guidance:** UI displays an informative failure banner with direct links to management pages (`/manager/orders`, `/manager/drivers`, `/manager/vehicles`).

### B. Data Integrity / System Error (`DATA_INTEGRITY_ERROR` or `INFRASTRUCTURE_ERROR`)
- **Cause:** Missing pharmacy geocoding coordinates, unconfigured warehouse, database network disconnection.
- **Action:** Halts immediately in Stage 3 or 8 before running the solver.
- **Safety Lock:** Zero database corruption; previous schedule preserved.
- **Manager Guidance:** Links manager directly to `/manager/pharmacies` to geocode addresses.

---

## 5. 7 Verified Operational Test Scenarios

The test suite in `integration_backend/test_scheduling_intelligence.py` systematically verifies all 7 scenarios:

| # | Scenario | Expected Outcome | Stage Halting | Schedule Preservation | Status |
| :- | :--- | :--- | :--- | :--- | :--- |
| **1** | Normal Feasible Schedule | `FEASIBLE` (12/12 Stages pass) | None (Stage 12 committed) | New schedule committed | **PASSED** |
| **2** | Insufficient Vehicle Capacity | `INFEASIBLE` | Stage 7 FAILED | Previous schedule preserved | **PASSED** |
| **3** | Unavailable Driver | `INFEASIBLE` | Stage 4 FAILED | Previous schedule preserved | **PASSED** |
| **4** | Unavailable Vehicle | `INFEASIBLE` | Stage 6 FAILED | Previous schedule preserved | **PASSED** |
| **5** | Impossible Time Window | `INFEASIBLE` | Stage 9 FAILED | Previous schedule preserved | **PASSED** |
| **6** | Missing Pharmacy Coordinates | `ERROR` (Data Integrity) | Stage 3 FAILED | Previous schedule preserved | **PASSED** |
| **7** | Routing Provider Outage | `FEASIBLE` (with Fallback) | Stage 8 WARNING | Matrix fallback committed | **PASSED** |

---

## 6. End-to-End Verification Summary

All three test suites run with 100% pass rates:
- `test_scheduling_intelligence.py`: **7/7 PASSED** (in 30.69s)
- `test_integration.py`: **12/12 PASSED** (in 19.33s)
- `test_daa_engine.py`: **11/11 PASSED** (in 10.74s)
- Frontend Production Bundle: `npm run build` completed with **0 errors**.
