# High-Level Design: Smart Coffee Vending Machine Fleet

## 1. Problem Statement & Clarifying Questions

Design a smart specialty coffee kiosk and fleet management backend supporting customizable beverages (espresso shots, milk, sugar, syrups), contactless/cash payments, and real-time ingredient replenishment alerts.

1. **Q: Are recipes and add-on pricing configurable from the cloud without firmware reflashing?**
   **A:** Yes. The cloud fleet service pushes versioned recipe & pricing manifests over MQTT/HTTPS; the kiosk caches them locally for offline operation.
2. **Q: What happens if milk runs out mid-way through a multi-ingredient drink?**
   **A:** The machine performs an atomic check-and-deduct across *all* required ingredients (`coffee_beans`, `water`, `milk`, `sugar`, `cup`) before starting the grinder/boiler. If any ingredient is insufficient, the order is rejected and payment is refunded.
3. **Q: How are cleaning cycles and boiler temperature faults handled?**
   **A:** Thermal/cleaning interlocks transition the machine to `OutOfService` / `Maintenance` and emit a critical alert to the ops dashboard.
4. **Q: What scale should the backend support?**
   **A:** 20,000 kiosks serving 150 cups/kiosk/day (`3M drinks/day`).

---

## 2. Back-of-the-Envelope Capacity Estimation

- **Fleet:** 20,000 kiosks, ~6 ingredient hoppers each.
- **Orders:** `3,000,000 / 86,400 ≈ 35 avg QPS`, `~200 peak QPS` (8–10 AM).
- **Telemetry:** 1 message/min/kiosk = `333 QPS`.
- **Storage per Year:**
  - Order + recipe snapshot ≈ 500 B -> `3M * 365 * 500 B ≈ 547 GB/year`.
- **Redis RAM:**
  - `20,000 kiosks * 2 KB ≈ 40 MB`.

---

## 3. Requirements

### Functional
- Select base beverage (`Espresso`, `Latte`, `Cappuccino`) and stack add-ons (`ExtraEspressoShot`, `Milk`, `Sugar`, `CaramelSyrup`).
- Compute dynamic price and aggregated ingredient recipe via Decorator Pattern.
- Accept payment, compute change, atomically deduct all ingredients, and brew.
- Emit low-ingredient alerts when any hopper drops below its threshold.

### Non-Functional
- **Atomicity:** Zero partial ingredient deductions on failed orders.
- **Concurrency:** `RLock` protects both the machine state machine and ingredient inventory.
- **Responsiveness:** Local UI + brewing control `< 50 ms`.

---

## 4. High-Level Architecture

```mermaid
graph TD
    Kiosk["Smart Coffee Kiosk (Touch UI + State Machine)"] -->|MQTT / TLS| Broker["IoT MQTT Broker"]
    Broker --> Ingest["Fleet Telemetry & Order Service"]
    Ingest --> Postgres["PostgreSQL (Kiosks, Recipes, Orders)"]
    Ingest --> Kafka["Kafka (Low-Ingredient & Cleaning Alerts)"]
    Kafka --> Supply["Supply & Refill Dispatcher"]
    AdminUI["React Kiosk Ops Console"] -->|REST + SSE| API["Fleet API"]
    API --> Postgres
```

---

## 5. API Design

### `POST /v1/kiosks/{kiosk_id}/orders`
Headers: `Idempotency-Key: <uuid>`
```json
{
  "base_beverage": "LATTE",
  "addons": ["EXTRA_ESPRESSO_SHOT", "CARAMEL_SYRUP", "SUGAR"],
  "total_price": "195.00",
  "payment_method": "UPI"
}
```

### `PUT /v1/kiosks/{kiosk_id}/ingredients/{ingredient_type}/refill`
```json
{
  "added_units": 500,
  "operator_id": "op_19"
}
```

---

## 6. Database Schema & Indexes

```sql
CREATE TABLE kiosk_ingredients (
    kiosk_id        VARCHAR(64) NOT NULL,
    ingredient      VARCHAR(32) NOT NULL,
    quantity        INT NOT NULL CHECK (quantity >= 0),
    low_threshold   INT NOT NULL,
    unit            VARCHAR(16) NOT NULL,
    PRIMARY KEY (kiosk_id, ingredient)
);

CREATE INDEX idx_ingredients_low
    ON kiosk_ingredients (kiosk_id)
    WHERE quantity <= low_threshold;
```

---

## 7. Deep Dives & Failure Modes

1. **Atomic Multi-Ingredient Deduction:**
   `IngredientInventory.consume(recipe)` validates *all* ingredients under a single `Lock` before mutating *any* hopper count, preventing partial deduction when e.g. `coffee_beans` is present but `milk` is depleted.
2. **Decorator Composition vs Combinatorial Subclasses:**
   Instead of `LatteWithExtraShotAndCaramelAndSugar` classes, `BeverageDecorator` dynamically wraps any `Beverage`, summing `cost()` and merging `recipe()` dictionaries cleanly.
3. **React Kiosk Touchscreen & Ops UI:**
   Touchscreen UI uses optimistic add-on price calculation matching the backend Decorator rules; Ops Console subscribes to SSE for `LowIngredientAlert` badges.

---

## 8. Observability & Tradeoffs

- **Metrics:** `coffee_brew_success_rate`, `low_ingredient_alerts_total`, `avg_brew_duration_sec`, `payment_refund_rate`.
- **Alerts:** Page supply team when any kiosk reports `coffee_beans` or `cups` below 15% capacity.

| Decision | Chosen | Alternative | Tradeoff |
|---|---|---|---|
| Beverage Customization | Decorator Pattern | Static Menu Enum | O(1) to add new syrups/toppings without class explosion |
| Ingredient Deduction | All-or-Nothing Lock | Sequential Deduct + Compensate | Simpler, zero transient negative/partial state |
