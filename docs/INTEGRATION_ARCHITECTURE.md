# MEDIROUTE — Phase 6: Three-Engine Integration Architecture

## 1. Strict Three-Engine Architectural Invariant

MediRoute is structured strictly into three core engineering disciplines, unified by a FastAPI REST Integration Layer:

```
┌────────────────────────────────────────────────────────┐
│                   ENGINE 1: WT                         │
│   React 18 + Vite + JavaScript + Modular CSS          │
│   (Manager Command Centre & Mobile Driver Portal)      │
└──────────────────────────┬─────────────────────────────┘
                           │ HTTP / JSON (Proxy :5173/api)
                           ▼
┌────────────────────────────────────────────────────────┐
│               FASTAPI INTEGRATION LAYER                │
│   Coordinates requests, JWT RBAC, and data flow        │
│   (Strictly an Integration Bridge, NOT a 4th engine)   │
└───────────────┬────────────────────────┬───────────────┘
                │                        │
                ▼                        ▼
┌───────────────────────────────┐ ┌──────────────────────────────┐
│        ENGINE 2: DAA          │ │        ENGINE 3: DBMS        │
│ Google OR-Tools CVRPTW Solver │ │ MySQL 8.0 / MariaDB 10.4     │
│ 10 Hard Operational Checks    │ │ ACID Transactions & History  │
│ Graph Routing Representation  │ │ Dual Relational Storage      │
└───────────────────────────────┘ └──────────────────────────────┘
```

- **Engine 1 = Web Technology (WT)**: React 18, Vite, Lucide icons, Recharts telemetry, Leaflet OSM maps, CSS variables design system.
- **Engine 2 = Data Structures & Algorithms (DAA)**: Python 3, Google OR-Tools CVRPTW solver, 10 hard constraints, road distance matrix, route sequence generator.
- **Engine 3 = Database Management Systems (DBMS)**: MySQL / MariaDB on `127.0.0.1:3306`, relational schema with 12 tables, indexes, ACID transactional integrity.
- **FastAPI Integration Layer**: Pure orchestrator and REST API bridge. Zero duplication of DAA solver math in React; zero MySQL queries in frontend.

---

## 2. Complete 10-Step Scheduling Integration Flow

When the Logistics Manager clicks **"Generate Optimised Schedule"** in the WT workspace:

1. **Fetch Eligible Orders**: FastAPI queries MySQL `orders` table for all pending and undelivered consignments (`WHERE status IN ('PENDING', 'SCHEDULED')`).
2. **Fetch Verified Pharmacies**: Reads verified coordinates and delivery time windows from `pharmacies` table.
3. **Fetch Central Warehouse**: Ingests ground-truth coordinates of Hubballi Central Warehouse (`APMC Commercial Yard, Amargol`).
4. **Fetch Available Drivers**: Reads active duty drivers from `drivers` table (`is_available = TRUE`).
5. **Fetch Available Vehicles**: Reads operational fleet units (`vehicles` table: Cargo Auto, Mini Tempo, Delivery Truck).
6. **Send Structured Input to DAA**: Builds validated `ProblemInput` Pydantic model and passes to Engine 2.
7. **Run Google OR-Tools Optimization**: Invokes `solve_delivery_schedule()` using CVRPTW solver with time and capacity dimensions.
8. **Validate 10 Hard Constraints**: Evaluates vehicle payload, driver roster, 8-hour shift cap, pharmacy time windows, road feasibility, exactly-once delivery, and warehouse start/return invariant.
9. **If Feasible**:
   - Commits active routes, stops, and order assignments to MySQL in a **single atomic transaction**.
   - Updates order statuses from `PENDING` to `SCHEDULED`.
   - Records real-time system notifications for the manager and assigned drivers.
10. **If Infeasible**:
   - Retains the previous valid schedule in DBMS without corruption (**Fallback Preservation**).
   - Generates root-cause diagnostic reports and constraint check telemetry.
   - Returns structured advisories and warnings to Engine 1 (WT).

---

## 3. Authentication & Role-Based Access Control (RBAC)

- **Manager Access**: Requires role `MANAGER`. Full control over order dispatching, fleet management, and algorithm execution.
- **Driver Access**: Requires role `DRIVER`. Strict row-level isolation: a driver can only view their own route (`/api/driver/my-route`) and mark delivery completion on stops assigned to them (`/api/driver/stops/{stop_id}/deliver`).
- **Security Standard**: PBKDF2-HMAC-SHA256 password verification with cryptographic salt; HS256 JWT tokens with expiration handling.

---

## 4. API Endpoints Contract

| Domain | Method | Endpoint | Description |
|---|---|---|---|
| **Health** | GET | `/api/health` | Verifies status of Integration Layer, DAA, and MySQL |
| **Auth** | POST | `/api/auth/login` | Authenticates Manager or Driver; issues JWT token |
| **Auth** | POST | `/api/auth/logout` | Revokes current user session |
| **Auth** | GET | `/api/auth/me` | Fetches authenticated user profile and role |
| **Dashboard** | GET | `/api/dashboard/summary` | Real-time KPI metrics aggregated from MySQL |
| **Dashboard** | GET | `/api/dashboard/activity` | Recent audit events and delivery dispatches |
| **Orders** | GET | `/api/orders` | Lists all pharmaceutical orders with filter parameters |
| **Orders** | POST | `/api/orders` | Creates new order with multiple line items in MySQL |
| **Orders** | GET | `/api/orders/{id}` | Inspects detailed order specification |
| **Orders** | PUT | `/api/orders/{id}` | Updates existing order record |
| **Orders** | DELETE | `/api/orders/{id}` | Cancels order and purges active assignments |
| **Pharmacies**| GET | `/api/pharmacies` | Lists verified partner pharmacies with coordinates |
| **Pharmacies**| POST | `/api/pharmacies` | Adds new pharmacy with geocoding verification |
| **Pharmacies**| PUT | `/api/pharmacies/{id}` | Updates pharmacy address or delivery window |
| **Drivers** | GET | `/api/drivers` | Lists driver roster with shift allocations |
| **Drivers** | POST | `/api/drivers` | Enrolls new delivery driver |
| **Drivers** | PUT | `/api/drivers/{id}` | Updates driver availability or shift hours |
| **Vehicles** | GET | `/api/vehicles` | Lists fleet units with payload capacities |
| **Vehicles** | POST | `/api/vehicles` | Registers new vehicle instance |
| **Vehicles** | PUT | `/api/vehicles/{id}` | Updates vehicle operational maintenance status |
| **Scheduling**| POST | `/api/schedule/generate`| Triggers 10-step DAA optimization and DBMS commit |
| **Scheduling**| POST | `/api/schedule/replan` | Re-executes solver when conditions change |
| **Scheduling**| GET | `/api/schedule/current` | Reads active planned routes from MySQL |
| **Scheduling**| GET | `/api/timetable` | Chronological dispatch timetable across all drivers |
| **Driver** | GET | `/api/driver/my-profile` | Authenticated driver profile |
| **Driver** | GET | `/api/driver/my-route` | Isolated route assignments for logged-in driver |
| **Driver** | PATCH | `/api/driver/stops/{id}/deliver`| Atomically records delivery completion |
| **Notifs** | GET | `/api/notifications` | Fetches system alerts and operational updates |
| **Notifs** | PATCH | `/api/notifications/{id}/read` | Acknowledges notification |

---

## 5. Verification Test Suite Results

The automated integration test suite (`integration_backend/test_integration.py`) verifies all 12 core test suites against live MySQL and Google OR-Tools:

```
test_integration.py::test_health_check PASSED               [  8%]
test_integration.py::test_auth_me PASSED                    [ 16%]
test_integration.py::test_dashboard_summary PASSED          [ 25%]
test_integration.py::test_list_orders PASSED                [ 33%]
test_integration.py::test_create_order PASSED               [ 41%]
test_integration.py::test_list_pharmacies PASSED            [ 50%]
test_integration.py::test_list_fleet_and_drivers PASSED     [ 58%]
test_integration.py::test_generate_schedule_workflow PASSED [ 66%]
test_integration.py::test_get_current_schedule_and_timetable PASSED [ 75%]
test_integration.py::test_driver_portal_view PASSED         [ 83%]
test_integration.py::test_driver_mark_delivered PASSED      [ 91%]
test_integration.py::test_notifications_flow PASSED         [100%]

============================= 12 passed in 17.85s =============================
```
