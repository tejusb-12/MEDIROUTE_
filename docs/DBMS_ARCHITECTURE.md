# MEDIROUTE — ENGINE 3: DBMS ARCHITECTURE & SCHEMA

## 1. Database Overview

Engine 3 is the persistent relational database layer of MediRoute, running on **MySQL / MariaDB** (`mediroute_db`).

- **Database Name**: `mediroute_db`
- **Engine**: InnoDB (ACID-compliant transactions, Foreign Keys, Row-Level Locking)
- **Character Set / Collation**: `utf8mb4 / utf8mb4_unicode_ci`
- **Default Port**: `3306`
- **Administration UI**: phpMyAdmin (`http://localhost/phpmyadmin/`)

---

## 2. Entity-Relationship (ER) Diagram

```mermaid
erDiagram
    warehouse_config {
        varchar warehouse_id PK
        varchar name
        varchar address
        varchar city
        decimal latitude
        decimal longitude
        time working_hour_start
        time working_hour_end
        boolean is_active
        datetime created_at
    }

    users {
        varchar user_id PK
        varchar name
        varchar email UK
        varchar password_hash
        enum role
        enum account_status
        datetime created_at
    }

    pharmacies {
        varchar pharmacy_id PK
        varchar name
        varchar contact_phone
        varchar contact_email
        varchar address
        varchar area
        varchar city
        decimal latitude
        decimal longitude
        time delivery_window_start
        time delivery_window_end
        int service_time_mins
        boolean is_active
        boolean geocoding_verified
    }

    vehicles {
        varchar vehicle_id PK
        varchar name
        enum vehicle_type
        varchar registration_number UK
        decimal capacity_kg
        boolean is_available
        enum current_status
        text maintenance_notes
    }

    drivers {
        varchar driver_id PK
        varchar user_id FK,UK
        varchar name
        varchar contact_phone
        varchar license_number UK
        boolean is_available
        time shift_start
        time shift_end
        decimal max_daily_hours
        enum account_status
    }

    orders {
        varchar order_id PK
        varchar pharmacy_id FK
        date order_date
        enum priority
        enum status
        time delivery_window_start
        time delivery_window_end
        decimal total_weight_kg
        text notes
    }

    order_items {
        varchar item_id PK
        varchar order_id FK
        varchar medicine_name
        int quantity
        decimal unit_weight_kg
        decimal total_item_weight_kg
    }

    routes {
        varchar route_id PK
        varchar driver_id FK
        varchar vehicle_id FK
        date schedule_date
        enum route_status
        decimal total_distance_km
        decimal total_duration_mins
        time warehouse_departure
        time expected_warehouse_return
        time actual_warehouse_return
        datetime generation_timestamp
    }

    route_stops {
        varchar stop_id PK
        varchar route_id FK
        int stop_sequence
        varchar pharmacy_id FK
        varchar order_id FK
        time expected_arrival
        time expected_departure
        time actual_arrival
        enum delivery_status
        datetime completion_timestamp
        varchar recipient_name
        text delivery_notes
    }

    active_order_assignments {
        varchar order_id PK,FK
        varchar route_id FK
        datetime assigned_at
    }

    delivery_history {
        varchar history_id PK
        varchar order_id FK
        varchar route_id FK
        varchar driver_id FK
        varchar vehicle_id FK
        varchar pharmacy_id FK
        datetime delivered_at
        varchar recipient_name
        text delivery_notes
        decimal consignment_weight_kg
    }

    notifications {
        varchar notification_id PK
        varchar recipient_user_id FK
        enum notification_type
        varchar title
        text message
        varchar related_route_id FK
        varchar related_order_id FK
        boolean is_read
        datetime created_at
    }

    users ||--o| drivers : "has"
    pharmacies ||--o{ orders : "places"
    orders ||--|{ order_items : "contains"
    drivers ||--o{ routes : "operates"
    vehicles ||--o{ routes : "assigned_to"
    routes ||--|{ route_stops : "sequences"
    pharmacies ||--o{ route_stops : "stop_destination"
    orders ||--o{ route_stops : "fulfilled_by"
    orders ||--o| active_order_assignments : "locked_to_single_route"
    routes ||--o{ active_order_assignments : "holds"
    orders ||--o{ delivery_history : "permanent_audit_log"
    routes ||--o{ delivery_history : "completed_on"
    users ||--o{ notifications : "receives"
```

---

## 3. Core Database Tables (12 Tables)

| Table Name | Primary Key | Description |
| :--- | :--- | :--- |
| `warehouse_config` | `warehouse_id` | Single central warehouse (APMC Amargol, Hubballi). |
| `users` | `user_id` | Authentication identities with PBKDF2/SHA-256 hashed passwords. |
| `pharmacies` | `pharmacy_id` | 5 twin-city partner pharmacies with verified GPS coordinates. |
| `vehicles` | `vehicle_id` | 3 fleet classes: Cargo Auto (400kg), Mini Tempo (1000kg), Truck (2500kg). |
| `drivers` | `driver_id` | 3 commercial drivers linked 1:1 to User accounts with 8h shift cap. |
| `orders` | `order_id` | 18 sample medicine orders with delivery windows and priorities. |
| `order_items` | `item_id` | Multi-item pharmaceutical line items with quantity & unit weight. |
| `routes` | `route_id` | Scheduled vehicle delivery routes originating and ending at warehouse. |
| `route_stops` | `stop_id` | Sequenced delivery stops on each route with ETAs and status. |
| `active_order_assignments` | `order_id` | Enforces that an order cannot be assigned to multiple active routes. |
| `delivery_history` | `history_id` | Permanent, immutable delivery proof & audit trail. |
| `notifications` | `notification_id` | Operational alerts for Manager Command Centre and Driver portal. |

---

## 4. Referential Integrity & Invariant Enforcements

1. **Zero Depot Terminology**:
   All database tables, column names, comments, and seed values strictly use **warehouse** (`warehouse_config`, `warehouse_departure`, `expected_warehouse_return`).
2. **Password Security**:
   Passwords stored in `users.password_hash` are salted cryptographic hashes. Plaintext passwords are never stored.
3. **No Duplicate Active Route Assignments**:
   Table `active_order_assignments` has `order_id` as its PRIMARY KEY. An attempt to assign an order to a second active route triggers a primary key collision / `OrderAssignmentError` and safely aborts the transaction.
4. **Delivery History Preservation**:
   When `mark_delivery_completed()` is called, the completed delivery is copied into `delivery_history` with the exact timestamp, receiving pharmacist name, vehicle, driver, and weight before being removed from active assignments.
5. **Idempotent Seeding**:
   `seed.sql` utilizes `INSERT ... ON DUPLICATE KEY UPDATE` syntax, ensuring that executing the seed file multiple times never creates duplicate rows or violates unique constraints.

---

## 5. phpMyAdmin Administration Guide

phpMyAdmin is running and preconfigured via XAMPP:

- **phpMyAdmin URL**: [http://localhost/phpmyadmin/](http://localhost/phpmyadmin/)
- **Server**: `127.0.0.1:3306` (MariaDB / MySQL)
- **Database**: `mediroute_db`
- **Username**: `root`
- **Password**: *(Blank by default)*

To inspect tables:
1. Open [http://localhost/phpmyadmin/](http://localhost/phpmyadmin/) in any web browser.
2. Click `mediroute_db` in the left sidebar tree.
3. Browse any of the 12 tables (`orders`, `pharmacies`, `vehicles`, `delivery_history`, etc.).
