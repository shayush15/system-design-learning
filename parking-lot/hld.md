# Parking Lot - High-Level Design (HLD)

## 1. Overview & Interview Pitch
A Parking Lot system manages vehicle entry, spot allocation across multiple floors, ticket generation, fee calculation, and payment processing at scale across multiple entry and exit gates.

---

## 2. Requirements

### Functional Requirements
- **Vehicle Entry:** Issue parking tickets based on vehicle type and available spots.
- **Spot Assignment:** Automatically assign the nearest available parking spot matching the vehicle size (Motorcycle, Compact, Large, Electric).
- **Vehicle Exit:** Scan ticket, calculate fee based on parking duration and vehicle type, process payment, and free up the parking spot.
- **Real-Time Display:** Update LED display boards with real-time vacancy counts per floor and spot type.

### Non-Functional Requirements
- **Low Latency:** Entry and exit gate operations must respond in < 500ms.
- **High Availability:** Entry/exit terminals must remain functional even if backend analytics fail.
- **Strong Consistency:** Spot allocation must be strongly consistent to avoid double booking the same slot.

---

## 3. Core Entities
- **ParkingLot:** Root container for floors and gates.
- **ParkingFloor:** Contains parking spots and floor display boards.
- **ParkingSpot:** Specific slot with size type and occupancy status.
- **Vehicle:** Represents the entering vehicle (Car, Truck, Motorcycle).
- **ParkingTicket:** Represents issued ticket containing entry time, spot assigned, and status.
- **Payment:** Transaction record linked to a ticket.

---

## 4. High-Level Architecture & Request Flow Diagram

```mermaid
graph TD
    %% Clients / Terminals
    Entry[Entry Gate Terminal] -->|1. Vehicle Arrival & Plate Scan| Gateway[API Gateway]
    Exit[Exit Gate Terminal] -->|5. Ticket Scan / Checkout| Gateway

    %% Gateway Routing
    Gateway -->|Route Request| Service[Parking Lot Service Cluster]

    %% Core Workflows
    subgraph Core Workflows & Data Storage
        Service -->|2. Check/Decrement Vacancy Counter| Redis[(Redis Cache <br/> - Real-time Slot Counters <br/> - Fast Lookups)]
        Service -->|3. Acquire Row Lock & Insert Ticket| DB[(Relational DB <br/> - ACID Transactions <br/> - Tables: Spots, Tickets, Payments)]
        Service -->|4. Publish Vacency Update| PubSub[Redis Pub/Sub / WebSocket Broker]
        Service -->|6. Process Payment| Payment[External Payment Gateway]
    end

    %% Real-time Updates
    PubSub -->|7. Push New Count| Display[LED Display Boards / Floor Screens]
```

### End-to-End Request Flows
1. **Vehicle Entry Flow:**
   - **Step 1:** The vehicle arrives at the **Entry Gate Terminal**. The camera scans the license plate, and the driver selects the vehicle type (`CAR`, `TRUCK`, etc.).
   - **Step 2:** The request hits the **API Gateway**, which routes it to the **Parking Lot Service**.
   - **Step 3:** The service checks **Redis** for available slot counters. If available, it queries the **Relational DB** using row-level locking (`SELECT ... FOR UPDATE`) to claim a specific `parking_spot` and inserts a new `parking_ticket`.
   - **Step 4:** The service decrements the counter in Redis and publishes an update via **Pub/Sub** to update the **LED Display Boards**.
   - **Step 5:** The entry terminal prints and dispenses the physical/digital ticket to the driver.

2. **Vehicle Exit & Checkout Flow:**
   - **Step 1:** The vehicle arrives at the **Exit Gate Terminal** and scans its `parking_ticket`.
   - **Step 2:** The **Parking Lot Service** retrieves the ticket details, calculates the duration, and applies the pricing strategy.
   - **Step 3:** The service calls the **External Payment Gateway** to settle the fee.
   - **Step 4:** Upon successful payment, the service marks the ticket as `PAID`, updates the `parking_spot` status back to `is_free = true` in the **Relational DB**, and increments the free slot counter in **Redis**.
   - **Step 5:** The barrier gate opens, allowing the vehicle to exit.


---

## 5. API Design

### 1. Vehicle Entry
- **Endpoint:** `POST /api/v1/parking/entry`
- **Request Body:**
  ```json
  {
    "gate_id": "gate_entry_1",
    "license_plate": "ABC-1234",
    "vehicle_type": "CAR"
  }
  ```
- **Response (200 OK):**
  ```json
  {
    "ticket_id": "tkt_89f73e",
    "spot_id": "floor_2_spot_45",
    "entry_time": "2026-12-01T13:00:00Z"
  }
  ```

### 2. Vehicle Exit & Checkout
- **Endpoint:** `POST /api/v1/parking/exit`
- **Request Body:**
  ```json
  {
    "gate_id": "gate_exit_1",
    "ticket_id": "tkt_89f73e"
  }
  ```
- **Response (200 OK):**
  ```json
  {
    "ticket_id": "tkt_89f73e",
    "fee": 15.00,
    "currency": "USD",
    "status": "PAID"
  }
  ```

---

## 6. Database Schema (High-Level Relational DB)

### `parking_spots`
| Column Name | Data Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | VARCHAR(36) | PRIMARY KEY | Unique Spot ID |
| `floor_number` | INT | NOT NULL | Floor index |
| `spot_type` | VARCHAR(20) | NOT NULL | COMPACT, LARGE, ELECTRIC, etc. |
| `is_free` | BOOLEAN | NOT NULL | Occupancy status |

### `parking_tickets`
| Column Name | Data Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | VARCHAR(36) | PRIMARY KEY | Unique Ticket ID |
| `license_plate` | VARCHAR(20) | NOT NULL | Vehicle plate |
| `spot_id` | VARCHAR(36) | FOREIGN KEY | Assigned spot |
| `entry_time` | TIMESTAMP | NOT NULL | Check-in timestamp |
| `exit_time` | TIMESTAMP | NULL | Check-out timestamp |
| `status` | VARCHAR(20) | NOT NULL | ACTIVE, PAID, LOST |

### `payments`
| Column Name | Data Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `id` | VARCHAR(36) | PRIMARY KEY | Unique Payment ID |
| `ticket_id` | VARCHAR(36) | FOREIGN KEY | Associated ticket |
| `amount` | DECIMAL(10,2) | NOT NULL | Charged fee |
| `payment_status`| VARCHAR(20) | NOT NULL | SUCCESS, FAILED |

---

## 7. How Requirements (FR & NFR) are Satisfied

### Satisfying Functional Requirements
- **Vehicle Entry & Spot Assignment:** Handled via `POST /api/v1/parking/entry`, which queries the relational DB / Redis cache to locate the nearest available spot matching the vehicle type, assigns it atomically, and generates a `ParkingTicket`.
- **Vehicle Exit & Payment:** Handled via `POST /api/v1/parking/exit`, which scans the ticket, computes duration, invokes the pricing strategy, processes the payment, and marks the slot as free (`is_free = true`).
- **Real-Time Display:** Powered by the Redis cache counters and WebSockets pushing vacancy updates to LED display boards instantly upon check-in and check-out.

### Satisfying Non-Functional Requirements
- **Low Latency (< 500ms):** Achieved by indexing `parking_spots` and using Redis for fast availability lookups rather than scanning large tables.
- **Strong Consistency (CP System):** Achieved via ACID-compliant relational database transactions and row-level locking (`SELECT ... FOR UPDATE`) when assigning a parking spot, preventing double-bookings. 
  *(Note on CAP Theorem: Because slot allocation requires strict consistency to avoid double-booking the same physical parking spot, our core booking path is a **CP** system. During a network partition, we prioritize consistency over absolute availability for new entries).*
- **High Availability (Graceful Degradation):** While the core booking engine prioritizes consistency (CP), the system ensures high availability for gate hardware and egress traffic by decoupling read-heavy components (like LED display boards via Redis) and ensuring stateless microservices.

---

## 8. Technology Choices & Justification

- **Relational Database (MySQL / PostgreSQL):** 
  - *Why:* Parking lots require **Strong Consistency (ACID)**. We cannot tolerate double-booking a single parking slot. Relational databases support row-level locks (`SELECT ... FOR UPDATE`) and foreign key constraints between tickets, spots, and payments.
- **Redis (In-Memory Data Store):**
  - *Why:* To maintain real-time vacancy counters per floor and spot type for LED display boards. Redis offers sub-millisecond atomic counter increments/decrements (`DECR`, `INCR`), offloading heavy read traffic from the primary relational database.
- **API Gateway:**
  - *Why:* Acts as a single entry point for all entry and exit gate terminals, handling rate limiting, TLS termination, request routing, and authentication before hitting internal microservices.
- **WebSockets / Pub-Sub:**
  - *Why:* Required for real-time bidirectional communication with LED display boards at each floor entrance so vacancy numbers update instantly without polling.

