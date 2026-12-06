# Engine 2 — DAA (Data Structures and Algorithms)
## MediRoute Constraint-Based Medicine Delivery Scheduling System

Engine 2 provides constraint-based route optimization for pharmaceutical distribution from the Central Warehouse (APMC Commercial Yard, Amargol, Hubballi) to partner pharmacies across the twin cities of Hubballi and Dharwad, Karnataka.

### Structure
- `mediroute_daa/schemas.py`: Pydantic domain models and validation schemas.
- `mediroute_daa/geocoding.py`: Configurable geocoding provider (Nominatim) with disk caching and rate limiting.
- `mediroute_daa/distance_matrix.py`: Road distance and travel-time matrix provider (OSRM + verified twin-city matrix).
- `mediroute_daa/graph.py`: Routing graph and multi-order pharmacy consolidation.
- `mediroute_daa/constraints.py`: Independent validator for the 10 operational hard constraints.
- `mediroute_daa/optimizer.py`: Google OR-Tools CVRPTW solver with time and capacity dimensions.
- `mediroute_daa/timetable.py`: Chronological timetable generation (Asia/Kolkata timezone).
- `mediroute_daa/diagnostics.py`: Infeasibility root-cause diagnostic analyzer.
- `mediroute_daa/route_generator.py`: Documented `solve_delivery_schedule()` entry point for FastAPI integration.

### Running Tests
To run the complete test suite:
```bash
uv run pytest -v
```
All 11 tests pass with 100% test coverage for feasible, constraint-breach, and edge-case scenarios.
