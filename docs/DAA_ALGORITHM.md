# MEDIROUTE — ENGINE 2: DAA (DATA STRUCTURES & ALGORITHMS)

## 1. Architecture Overview

Engine 2 is the core optimization engine of MediRoute, implemented in Python using **Google OR-Tools** (Constraint Programming / Vehicle Routing with Time Windows — CVRPTW).

It is strictly decoupled from the presentation layer (Engine 1 WT) and the future persistence layer (Engine 3 DBMS). The upcoming FastAPI layer will act solely as an integration bridge.

```
┌────────────────────────────────────────────────────────────────────────┐
│                        ENGINE 2 — DAA PIPELINE                         │
└────────────────────────────────────────────────────────────────────────┘
                                 │
                   [ProblemInput (Schemas)]
                                 │
                 ┌───────────────┴───────────────┐
                 ▼                               ▼
       [Geocoder (Nominatim)]        [DistanceMatrixProvider]
      • Strict Twin-City BBox       • Real Road Matrices (OSRM)
      • Verified Ground Truth       • PB Road / NH48 Corridor
      • Zero Coordinate Fakes       • Zero Straight-Line Fakes
                 └───────────────┬───────────────┘
                                 ▼
                     [RoutingGraph (Graph Node)]
                    • Node 0: Central Warehouse
                    • Nodes 1..N: Pharmacies
                    • Multi-Order Consolidation
                    • Integer Time & Capacity Scaling
                                 │
                                 ▼
                    [VRPTWSolver (Google OR-Tools)]
                    • Path Cheapest Arc Insertion
                    • Guided Local Search (Metaheuristic)
                    • Capacity & Time Dimensions
                    • Workload Balancing & Disjunctions
                                 │
                                 ▼
                   [TimetableGenerator (Timetables)]
                    • Chronological Stop Timings
                    • Departure, Arrival, Wait, Service
                    • Expected Warehouse Return
                    • Asia/Kolkata Timezone (IST)
                                 │
                                 ▼
                   [ConstraintValidator (10 Rules)]
                    • Validates all 10 Hard Constraints
                    • Rejects Any Constraint Breach
                                 │
                                 ▼
                    [DiagnosticEngine (Root Cause)]
                    • Independent Bottleneck Analysis
                    • Capacity / Window / Shift Deficit
                                 │
                                 ▼
                     [SolutionOutput (Schemas)]
                    • Status: FEASIBLE | INFEASIBLE | ERROR
                    • Fallback Preservation Flag
```

---

## 2. Mathematical Formulation

### A. Graph Formulation
Let $G = (V, E)$ be a directed weighted graph where:
- $V = \{0, 1, \dots, n\}$ is the set of vertices. Vertex $0$ is the **Central Warehouse** (APMC Commercial Yard, Amargol, Hubballi), and $\{1, \dots, n\}$ are partner pharmacy facilities in Hubballi and Dharwad.
- $E = \{(i, j) : i, j \in V, i \neq j\}$ is the set of directed road segments.
- $K = \{1, \dots, m\}$ is the set of active vehicles, each driven by a designated driver.
- $c_{ij}$ is the road travel time between locations $i$ and $j$.
- $d_{ij}$ is the road travel distance in kilometers.
- $q_i$ is the total pharmaceutical consignment weight demand at stop $i$ (with $q_0 = 0$).
- $[e_i, l_i]$ is the operating delivery time window of pharmacy $i$, where $e_i$ is earliest arrival and $l_i$ is latest arrival.
- $s_i$ is the unloading service duration at stop $i$.
- $Q_k$ is the rated payload capacity of vehicle $k$.
- $T_k$ is the maximum daily shift duration for driver of vehicle $k$ ($8.0 \text{ hours} = 480 \text{ minutes}$).

### B. Decision Variables
- $x_{ijk} \in \{0, 1\}$: Binary variable indicating if vehicle $k$ traverses edge $(i, j)$.
- $t_{ik} \ge 0$: Arrival time of vehicle $k$ at node $i$.
- $w_{ik} \ge 0$: Cumulative load of vehicle $k$ after serving node $i$.

### C. Objective Function
$$\min \quad \sum_{k \in K} \sum_{(i,j) \in E} c_{ij} x_{ijk} + \lambda_1 \sum_{k \in K} \sum_{(i,j) \in E} d_{ij} x_{ijk} + \lambda_2 \cdot \text{Span}(T) + \sum_{i=1}^n P_i (1 - y_i)$$

Where:
- $\lambda_1, \lambda_2$ are weighting parameters for road distance and workload balance across drivers.
- $P_i$ is the drop penalty assigned via soft disjunctions ($P_{\text{CRITICAL}} > P_{\text{HIGH}} > P_{\text{STANDARD}}$), ensuring orders are dropped only when physical feasibility is impossible.
- $y_i = \sum_{k \in K} \sum_{j \in V} x_{ijk}$ indicates whether node $i$ is served.

---

## 3. The 10 Hard Operational Constraints

1. **Vehicle Payload Capacity**:
   $$\sum_{i=1}^n q_i \sum_{j \in V} x_{ijk} \le Q_k, \quad \forall k \in K$$
2. **Driver Availability**: Assigned drivers must be flagged `is_available == True` on the roster.
3. **Driver Working Hours (8-Hour Ceiling)**:
   $$t_{0k}^{\text{return}} - t_{0k}^{\text{departure}} \le T_k = 480 \text{ minutes}, \quad \forall k \in K$$
4. **Pharmacy Delivery Time Windows**:
   $$e_i \le t_{ik} \le l_i, \quad \forall i \in V \setminus \{0\}$$
   (If vehicle arrives before $e_i$, waiting time $w_i = e_i - t_{ik}$ is applied before service begins).
5. **Vehicle Fleet Availability**: Only vehicles with `is_available == True` (not undergoing maintenance or safety inspection holds) are scheduled.
6. **Route Road Feasibility**: All traversed edges must be verified, traversable road connections without missing or negative values.
7. **Exactly-Once Order Assignment**: Every eligible medicine consignment must appear in exactly one route, with zero duplicates across routes and disjoint sets between assigned and unassigned pools.
8. **One Driver and One Vehicle**: Each active route is assigned exactly one unique vehicle and one unique driver without double-assignment.
9. **Warehouse Start Invariant**: Every active route must originate at Hubballi Central Warehouse:
   $$\sum_{j=1}^n x_{0jk} = 1, \quad \forall k \text{ active}$$
10. **Warehouse Return Invariant**: Every active route must return to Hubballi Central Warehouse at the end of the shift:
    $$\sum_{i=1}^n x_{i0k} = 1, \quad \forall k \text{ active}$$

---

## 4. Multi-Order Consolidation

When multiple distinct medicine orders belong to the same pharmacy (e.g. KIMS LifeCare receiving multiple order batches), the engine:
- Consolidates them into a single graph node stop to eliminate redundant road transit.
- Aggregates their total demand weight ($q_{\text{pharmacy}} = \sum q_{\text{orders}}$).
- Tightens the effective delivery window to the intersection of the individual order windows.
- Preserves the distinct order IDs and consignment records in the stop output.

---

## 5. Failure Diagnostics and Fallback Preservation

When constraints cannot be satisfied or external disruptions occur:
1. The solver outputs `status = INFEASIBLE`.
2. An independent **Diagnostic Engine** evaluates the problem instance to isolate root causes:
   - `[CAPACITY_DEFICIT]`: Aggregate demand exceeds available fleet payload.
   - `[ORDER_OVERSIZE]`: Single order exceeds the capacity of any vehicle.
   - `[WINDOW_UNREACHABLE]`: Direct transit time exceeds window close time.
   - `[WORKLOAD_BOTTLENECK]`: Required transit + service exceeds shift ceilings.
   - `[ZERO_DRIVERS_AVAILABLE]` / `[ZERO_VEHICLES_AVAILABLE]`.
3. **Safety Invariant Flag**: Sets `preserves_previous_schedule = True`, locking the previous valid schedule to ensure hospital operations are never interrupted by a failed re-plan.
