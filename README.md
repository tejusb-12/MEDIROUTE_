# MEDIROUTE — Constraint-Based Medicine Delivery Scheduling System
## Hubballi–Dharwad Twin Cities Pharmaceutical Logistics Platform

[![Engine 1: WT React](https://img.shields.io/badge/Engine_1-WT_(React_+_Vite)-61DAFB?logo=react&logoColor=black)](engine1_wt/)
[![Engine 2: DAA OR-Tools](https://img.shields.io/badge/Engine_2-DAA_(Google_OR--Tools_CVRPTW)-FF6F00?logo=python&logoColor=white)](engine2_daa/)
[![Engine 3: DBMS MySQL](https://img.shields.io/badge/Engine_3-DBMS_(MySQL_8.0_ACID)-4479A1?logo=mysql&logoColor=white)](engine3_dbms/)
[![Integration: FastAPI](https://img.shields.io/badge/Integration-FastAPI_REST_+_WS-009688?logo=fastapi&logoColor=white)](integration_backend/)
[![Tests: 30/30 Passed](https://img.shields.io/badge/Tests-30%2F30_Passing_(100%25)-brightgreen)](integration_backend/)

---

## 1. Project Overview

**MediRoute** is an enterprise-grade, constraint-driven pharmaceutical logistics management system engineered specifically for the twin cities of **Hubballi–Dharwad, Karnataka**. 

The system solves the NP-hard **Capacitated Vehicle Routing Problem with Time Windows (CVRPTW)** to schedule critical daily medicine consignments from a single centralized **warehouse** to 5 major hospital and retail pharmacies across Hubballi and Dharwad.

### Key Capabilities
- **12-Stage Validation Pipeline:** Complete pre- and post-optimization verification before routes commit to persistent storage.
- **10 Hard Operational Constraints:** Vehicle payloads, pharmacy time windows, driver 8-hour shift limits, warehouse origin/return invariants, and exactly-once order assignment guarantees.
- **Dynamic Replanning & Failure Safety Lock:** Live re-optimization triggered by operational events (`NEW_ORDER_ADDED`, `ORDER_CANCELLED`, `DRIVER_UNAVAILABLE`, `VEHICLE_UNAVAILABLE`, `CAPACITY_CHANGED`, `TIME_WINDOW_CHANGED`, `COORDINATES_CHANGED`, `MANUAL_REPLAN`). On failure, the previous valid schedule is preserved 100% intact.
- **Completed Delivery Protection:** Stops and consignments already delivered by drivers are never revoked, deleted, or reassigned during replanning.
- **Role-Based Workspaces:** Dedicated high-density Logistics Command Centre for Managers and touch-optimized mobile web app for Drivers.

> **Strict Naming Standard:** The central distribution facility is strictly termed the **warehouse** (located at APMC Commercial Yard, Amargol). The term *depot* is strictly prohibited.

---

## 2. Three-Engine Architecture

MediRoute enforces a strict **3-Engine Architecture** where each engine represents a fundamental computer science discipline:

```mermaid
flowchart TD
    subgraph Engine1 [Engine 1: WT (Web Technology)]
        WT_UI[React 18 + Vite]
        WT_MAP[Interactive Leaflet Road Map]
        WT_MGR[Manager Command Centre]
        WT_DRV[Driver Mobile Field App]
    end

    subgraph IntegrationLayer [Integration Layer: FastAPI (Not a 4th Engine)]
        API_GW[FastAPI REST & WebSocket Gateway]
        AUTH[JWT Role-Based Auth]
        STAGE[12-Stage Pipeline Orchestrator]
    end

    subgraph Engine2 [Engine 2: DAA (Design & Analysis of Algorithms)]
        DAA_SOLVER[Google OR-Tools CVRPTW Solver]
        DAA_MAT[Hubballi-Dharwad Distance/Time Matrices]
        DAA_VAL[10 Hard Constraint Validator]
        DAA_TIME[Dispatch Timetable Generator]
    end

    subgraph Engine3 [Engine 3: DBMS (Database Management Systems)]
        DBMS_SQL[MySQL 8.0 Relational Store]
        DBMS_HIST[schedule_history Versioned Audit Trail]
        DBMS_ACID[ACID Transaction Manager]
    end

    Engine1 <-->|REST API + WebSockets| IntegrationLayer
    IntegrationLayer <-->|Pydantic In-Memory Objects| Engine2
    IntegrationLayer <-->|PyMySQL Connection Pool| Engine3
```

- **Engine 1 — Web Technology (WT):** React 18, Vite, Lucide Icons, and React-Leaflet. Provides high-density logistics telemetry for Command Centre managers and a touch-first field interface for delivery drivers.
- **Engine 2 — Design & Analysis of Algorithms (DAA):** Python 3 and Google OR-Tools. Solves the CVRPTW mathematical formulation with verified road network matrices along PB Road and NH-48.
- **Engine 3 — Database Management Systems (DBMS):** MySQL 8.0. Normalized 3NF relational schema with 12 tables, foreign key constraints, indexes, and transactional ACID consistency.
- **Integration Layer:** FastAPI. Serves strictly as a stateless integration bridge. **Not a fourth engine.**

---

## 3. Entity-Relationship (ER) Diagram

```mermaid
erDiagram
    users ||--o{ drivers : "has profile"
    users ||--o{ notifications : "receives"
    warehouse_config ||--o{ routes : "origin and return"
    pharmacies ||--o{ orders : "places"
    pharmacies ||--o{ route_stops : "delivery location"
    vehicles ||--o{ routes : "assigned to"
    drivers ||--o{ routes : "operates"
    drivers ||--o{ delivery_history : "delivers"
    orders ||--|{ order_items : "contains"
    orders ||--o{ active_order_assignments : "assigned via"
    routes ||--|{ route_stops : "consists of"
    routes ||--o{ active_order_assignments : "contains orders"
    schedule_history ||--o{ schedule_history : "previous schedule"

    users {
        string user_id PK
        string email UK
        string password_hash
        string role "MANAGER | DRIVER"
        string full_name
    }
    warehouse_config {
        string warehouse_id PK
        string name
        decimal latitude
        decimal longitude
        time working_hour_start
        time working_hour_end
    }
    pharmacies {
        string pharmacy_id PK
        string name
        string address
        decimal latitude
        decimal longitude
        time delivery_window_start
        time delivery_window_end
        int service_time_mins
    }
    vehicles {
        string vehicle_id PK
        string name
        string vehicle_type "CARGO_AUTO | MINI_TEMPO | DELIVERY_TRUCK"
        decimal capacity_kg
        boolean is_available
    }
    drivers {
        string driver_id PK
        string user_id FK
        string name
        time shift_start
        time shift_end
        decimal max_daily_hours
    }
    orders {
        string order_id PK
        string pharmacy_id FK
        decimal total_weight_kg
        string priority "STANDARD | HIGH | CRITICAL"
        string status "PENDING | SCHEDULED | DELIVERED | CANCELLED"
    }
    routes {
        string route_id PK
        string driver_id FK
        string vehicle_id FK
        date schedule_date
        string route_status "PLANNED | IN_TRANSIT | COMPLETED"
        decimal total_distance_km
        decimal total_duration_mins
    }
    route_stops {
        string stop_id PK
        string route_id FK
        int stop_sequence
        string pharmacy_id FK
        string order_id FK
        time expected_arrival
        time expected_departure
        string delivery_status "SCHEDULED | DELIVERED | SKIPPED"
    }
    schedule_history {
        string schedule_id PK
        int schedule_version
        date schedule_date
        string generation_status "APPLIED | FEASIBLE | INFEASIBLE"
        string replan_trigger
        string replan_reason
        string previous_schedule_id FK
        json routes_snapshot
    }
```

---

## 4. DAA Mathematical Formulation

The core dispatch problem is formulated as a **Capacitated Vehicle Routing Problem with Time Windows (CVRPTW)**:

$$\min \sum_{k \in V} \sum_{i \in N} \sum_{j \in N} c_{ij} \cdot x_{ijk}$$

**Subject to:**
1. **Warehouse Invariant (Start & End):** Every active vehicle $k$ starts and ends at warehouse index $0$:
   $$\sum_{j \in N \setminus \{0\}} x_{0jk} = 1, \quad \sum_{i \in N \setminus \{0\}} x_{i0k} = 1 \quad \forall k \in V$$
2. **Exactly-Once Delivery:** Every consignment stop $i \in N \setminus \{0\}$ is visited exactly once:
   $$\sum_{k \in V} \sum_{i \in N, i \ne j} x_{ijk} = 1 \quad \forall j \in N \setminus \{0\}$$
3. **Vehicle Capacity:** Total consignment weight on vehicle $k$ cannot exceed rated capacity $Q_k$:
   $$\sum_{i \in N \setminus \{0\}} q_i \sum_{j \in N} x_{ijk} \le Q_k \quad \forall k \in V$$
4. **Time Windows:** Vehicle arrival time $T_i$ at pharmacy $i$ must fall within operating receiving hours $[e_i, l_i]$:
   $$e_i \le T_i \le l_i \quad \forall i \in N$$
5. **Driver Working Hours:** Total shift time (travel + waiting + unloading service) cannot exceed statutory limit $H_{max} = 8.0\text{ hours}$:
   $$T_{return, k} - T_{depart, k} \le 480\text{ mins} \quad \forall k \in V$$

---

## 5. Live Demonstration Credentials & URLs

The platform is running live on the local development environment:

| Service | Access URL | Description |
|---|---|---|
| **Engine 1 (WT Frontend)** | `http://localhost:5173` | React/Vite UI (Manager Command Centre & Driver Mobile App) |
| **Integration Layer API Docs** | `http://localhost:8000/docs` | OpenAPI / Swagger Interactive Testing Interface |
| **Engine 3 (MySQL DBMS)** | `127.0.0.1:3306` | MySQL 8.0 `mediroute_db` Ground Truth Database |

### Default User Credentials

| Role | Email | Password | Assigned Vehicle / Scope |
|---|---|---|---|
| **Logistics Manager** | `manager@mediroute.io` | `MediRoute2026!` | Full Command Centre Access (Scheduling, Fleet, Replan) |
| **Driver 1 (Auto)** | `rajesh@mediroute.io` | `MediRoute2026!` | Cargo Auto (`KA-25-A-1001`, 400 kg Payload) |
| **Driver 2 (Tempo)** | `anand@mediroute.io` | `MediRoute2026!` | Mini Tempo (`KA-25-B-2002`, 1,000 kg Payload) |
| **Driver 3 (Truck)** | `suresh@mediroute.io` | `MediRoute2026!` | Delivery Truck (`KA-25-TC-3003`, 2,500 kg Payload) |

---

## 6. Faculty Demonstration Sequence (10 Steps)

1. **Landing Page (`http://localhost:5173`):** Review brand identity, Hubballi–Dharwad twin-city network stats, and dual-role gateway.
2. **Manager Authentication:** Select "Logistics Manager" and sign in with `manager@mediroute.io` / `MediRoute2026!`.
3. **Manager Dashboard:** Inspect real-time KPI tiles (Active Orders, Fleet Readiness, Warehouse Telemetry, and Recent Dispatches).
4. **Orders & Pharmacies Ground Truth:** Review the 5 geocoded partner pharmacies and pending medical orders (cold-chain tagged).
5. **Scheduling Workspace:** Navigate to `/manager/scheduler`. Click **"Run Full 12-Stage Optimization Pipeline"**.
6. **Constraint Intelligence Inspection:** Observe the 12 pipeline stages execute in real time. Inspect the 10 hard constraint result cards with mathematical metrics.
7. **Spatial Visualization & Timetable:** Inspect the computed routes on the interactive Leaflet map (golden warehouse marker at APMC Amargol, color-coded routes along PB Road). Review the chronological timetable.
8. **Driver Field Execution:** In an incognito window or separate tab, navigate to `http://localhost:5173/login/driver`. Log in as `suresh@mediroute.io` / `MediRoute2026!`. View the driver's isolated active route. Click **"Mark Delivered"** on the first stop and enter recipient details.
9. **Real-Time Synchronisation:** Observe the instant toast alert and delivery notification in the Manager Notification Centre.
10. **Safety Lock Verification:** In the Manager Scheduling workspace, trigger a Replan with an impossible constraint (e.g. overcapacity). Observe that the solver halts with an `INFEASIBLE` diagnosis, alerts the manager, and preserves the active schedule in MySQL 100% intact.

---

## 7. Verification Test Results

All 30 unit, integration, and replanning tests pass with zero errors:

```bash
# Run Phase 9 Dynamic Replanning & Failure Management Test Suite:
pytest integration_backend/test_replanning_and_failure.py -v
# Result: 18 passed in 186s (100%)

# Run Three-Engine End-to-End Integration Test Suite:
pytest integration_backend/test_integration.py -v
# Result: 12 passed in 17s (100%)

# Frontend Production Build:
cd engine1_wt && npm run build
# Result: 2414 modules transformed, 0 errors, built in 4.46s
```

---

## 8. Technology Stack

- **Frontend:** React 18, Vite, React-Leaflet, Lucide Icons, Recharts, Framer Motion.
- **Backend:** Python 3.14, FastAPI, Uvicorn, Pydantic v2, PyJWT.
- **DAA Optimization:** Google OR-Tools 9.x, NumPy, SciPy.
- **Database:** MySQL 8.0, PyMySQL Connection Pool, phpMyAdmin.
- **Operating Environment:** Windows 11 / Linux compatible.
