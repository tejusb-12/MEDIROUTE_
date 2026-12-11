# MEDIROUTE — Architecture & System Design Specification

## 1. System Overview
**MediRoute** is an enterprise-grade Constraint-Based Medicine Delivery Scheduling System tailored for pharmaceutical logistics operating from a single centralized **warehouse** to 5 retail/hospital pharmacies situated across the twin cities of **Hubballi–Dharwad, Karnataka**.

The system is strictly divided into three specialized engines integrated through a lightweight API layer:
- **Engine 1 — WT (Web Technology):** React + Vite commercial-grade logistics command center & mobile-first driver interface.
- **Engine 2 — DAA (Design and Analysis of Algorithms):** Python + Google OR-Tools constraint-based routing optimizer (VRPTW/CVRPTW).
- **Engine 3 — DBMS (Database Management Systems):** MySQL persistent storage with strict relational integrity, ACID transactions, and spatial/operational indexing.
- **Integration Layer:** FastAPI — Stateless, high-speed asynchronous integration bridge (strictly NOT a fourth engine).

> **Core Rule:** The term **warehouse** is strictly used throughout code, comments, database schemas, and documentation. The term *depot* is completely forbidden.

---

## 2. Strict Engine Architecture & Responsibilities

```
+-----------------------------------------------------------------------------------+
|                           ENGINE 1: WEB TECHNOLOGY (WT)                           |
|  - Manager Command Center: Dark theme, telemetry, fleet status, route dispatch    |
|  - Driver Mobile-First Web App: Assigned route, stop list, OTP/delivery proof     |
|  - Interactive Map: Leaflet + OpenStreetMap with live routes and Hubballi markers |
+-----------------------------------------------------------------------------------+
                                         |
                                         | HTTP / JSON REST APIs
                                         v
+-----------------------------------------------------------------------------------+
|                        FASTAPI BACKEND INTEGRATION LAYER                          |
|             (Stateless integration glue — strictly NOT a fourth engine)           |
|  - JWT Authentication & RBAC (Manager vs Driver)                                  |
|  - Request Orchestration & Schema Validation (Pydantic)                           |
|  - Live Delivery Notification Broadcasting                                        |
+-----------------------------------------------------------------------------------+
                   |                                           |
                   | Generates / Replans Routes                | Reads / Writes Data
                   v                                           v
+------------------------------------+   +------------------------------------------+
|      ENGINE 2: DAA (ALGORITHMS)    |   |         ENGINE 3: DBMS (DATA)            |
|  - Google OR-Tools VRPTW Solver    |   |  - MySQL 8.0 Relational Database         |
|  - Hard & Soft Constraint Checks   |   |  - Strict Foreign Keys & Check Limits    |
|  - Capacity & Time Window Modeling |   |  - ACID Transactions for Dispatch/Proof  |
|  - Hubballi-Dharwad Road Matrix    |   |  - Auditing, Seed Data & phpMyAdmin View |
|  - Fallback to Prior Valid Route   |   |                                          |
+------------------------------------+   +------------------------------------------+
```

### Engine 1 — Web Technology (WT)
- **Framework:** React 18+ powered by Vite.
- **Manager Experience:** Dark logistics command dashboard (`#0b0f19` deep slate theme), real-time KPIs, inventory dispatch board, interactive Leaflet route visualizer, order management modals, driver assignment overrides, and schedule generation controls.
- **Driver Experience:** Mobile-first, responsive touch-optimized layout showing strictly the authenticated driver's assigned vehicle, sequential delivery stops, expected arrival times, pharmacy contact details, and one-tap delivery completion with status updates.

### Engine 2 — Design & Analysis of Algorithms (DAA)
- **Framework:** Python 3.14 + Google OR-Tools (`pywrapcp`).
- **Problem Formulation:** Capacitated Vehicle Routing Problem with Time Windows (CVRPTW).
- **Validated Constraints:**
  1. **Vehicle Capacity:** Aggregated medicine order volume/weight cannot exceed vehicle rated payload.
  2. **Driver Availability:** Driver active shift status and maximum daily working hours (e.g., 8-hour cap).
  3. **Time Windows:** Strict pharmacy delivery intervals (e.g., 09:00 - 11:00 AM; early arrival waits, late arrival incurs penalty or is infeasible).
  4. **Vehicle Availability:** Maintenance status, breakdown locks, and fleet availability.
  5. **Feasibility Guarantee:** Start at Hubballi Central Warehouse and return to Hubballi Central Warehouse.
  6. **Assignment Invariant:** Every eligible order assigned to exactly one vehicle/driver.
- **Fault-Tolerance:** If optimization fails or times out (30-second cap), the solver retains and returns the prior valid dispatch schedule alongside diagnostic reason codes.

### Engine 3 — Database Management Systems (DBMS)
- **RDBMS:** MySQL 8.0 (managed via phpMyAdmin on XAMPP).
- **Relational Entities:** `warehouses`, `pharmacies`, `vehicles`, `drivers`, `orders`, `schedules`, `schedule_stops`, `delivery_events`.
- **Integrity:** Enforced via foreign key constraints (`ON DELETE RESTRICT`), check constraints, composite unique indexes, and ACID transactions for critical actions (e.g., order dispatching and delivery marking).

---

## 3. Geographic Specification: Hubballi–Dharwad Twin Cities

### Central Warehouse (Single Logistics Hub)
- **Name:** Hubballi Central Pharmaceutical Logistics Hub
- **Location:** APMC Commercial Complex, Amargol, Hubballi
- **Coordinates:** `15.3920° N, 75.0980° E`
- **Strategic Advantage:** Located directly on PB Road (Old NH4), equidistant between central Hubballi and central Dharwad.

### 5 Client Pharmacies
1. **KIMS LifeCare Pharmacy**
   - Address: KIMS Hospital Campus, Vidyanagar, Hubballi
   - Coordinates: `15.3715° N, 75.1235° E`
   - Window: `09:00 - 11:30` (High priority morning batch)
2. **Lifeline Medicos**
   - Address: Court Circle, Lamington Road, Hubballi
   - Coordinates: `15.3582° N, 75.1411° E`
   - Window: `10:00 - 13:00`
3. **City Health Pharma**
   - Address: CBT Bus Terminal Road, Durgad Bail, Hubballi
   - Coordinates: `15.3490° N, 75.1385° E`
   - Window: `11:00 - 14:00`
4. **Dharwad Central MedStore**
   - Address: Subhas Road, Near Old Bus Stand, Dharwad
   - Coordinates: `15.4565° N, 75.0082° E`
   - Window: `12:00 - 15:30`
5. **Jubilee Circle Pharma**
   - Address: Jubilee Circle, PB Road, Dharwad
   - Coordinates: `15.4628° N, 75.0145° E`
   - Window: `13:30 - 17:00`

### Vehicle Fleet Classes
- **Cargo Auto (Class A):** Payload capacity 400 kg. Agile, suitable for congested market areas (e.g., CBT/Durgad Bail).
- **Mini Tempo (Class B):** Payload capacity 1,000 kg. High versatility, serves mid-tier suburban routes.
- **Delivery Truck (Class C):** Payload capacity 2,500 kg. High volume, serves intercity warehouse-to-Dharwad bulk transit.

---

## 4. End-to-End Manager-to-Driver Workflow

```mermaid
sequenceDiagram
    autonumber
    actor M as Logistics Manager
    participant WT_M as Engine 1: Manager UI
    participant API as FastAPI Integration
    participant DAA as Engine 2: DAA Optimizer
    participant DBMS as Engine 3: MySQL DB
    actor D as Delivery Driver
    participant WT_D as Engine 1: Driver Mobile UI

    Note over M,WT_M: Phase A: Order Ingestion & Preparation
    M->>WT_M: Log in & inspect ~18 sample orders
    WT_M->>API: GET /api/v1/orders
    API->>DBMS: SELECT * FROM orders WHERE status = 'PENDING'
    DBMS-->>API: Orders, Pharmacy Locations, Demands
    API-->>WT_M: Display orders in Command Center

    Note over M,WT_M: Phase B: Schedule Optimization
    M->>WT_M: Click "Generate Optimised Schedule"
    WT_M->>API: POST /api/v1/routing/solve
    API->>DBMS: Fetch active drivers, available vehicles, pending orders
    DBMS-->>API: Vehicle capacities, time windows, coordinates
    API->>DAA: invoke solve_vrptw(problem_instance)
    DAA->>DAA: Compute road matrix, enforce time windows & capacities
    DAA-->>API: Solution (Feasible routes, vehicle assignments, sequence, ETAs)
    API->>DBMS: BEGIN TRANSACTION: Insert schedules & schedule_stops, update order status -> 'SCHEDULED'
    DBMS-->>API: COMMIT
    API-->>WT_M: Returns interactive route map & dispatch plan

    Note over D,WT_D: Phase C: Driver Execution & Proof
    D->>WT_D: Driver Login (Driver ID & credentials)
    WT_D->>API: GET /api/v1/driver/assigned-route
    API->>DBMS: SELECT schedule for authenticated driver
    DBMS-->>API: Assigned Vehicle, Stop Sequence, Pharmacy Details
    API-->>WT_D: Mobile-first Route Card & Navigation Stops
    D->>WT_D: Arrives at Pharmacy & clicks "Confirm Delivery"
    WT_D->>API: POST /api/v1/driver/complete-stop (stop_id, order_ids)
    API->>DBMS: UPDATE orders SET status = 'DELIVERED', log delivery_event
    DBMS-->>API: Success
    API-->>WT_M: Broadcast real-time notification to Manager Command Center
    API-->>WT_D: Update next stop ETA & progress bar
```

