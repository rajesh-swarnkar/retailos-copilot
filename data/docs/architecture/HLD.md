# High-Level Design (HLD)
# Retail POS & Inventory Management System

## 1. Architecture

```text
                    ┌──────────────────────┐
                    │   POS Hardware       │
                    │ Scanner / Printer    │
                    │ Card Terminal        │
                    └──────────┬───────────┘
                               │
                               ▼
┌───────────────────────────────────────────────────────┐
│                    Angular POS                         │
│                                                       │
│ POS │ Products │ Inventory │ Payments │ Dashboard     │
└────────────────────────┬──────────────────────────────┘
                         │ REST
                         ▼
┌───────────────────────────────────────────────────────┐
│                 Spring Boot Backend                   │
│                                                       │
│ Controllers                                            │
│      ↓                                                │
│ Services                                               │
│      ↓                                                │
│ Repositories                                           │
└────────────────────────┬──────────────────────────────┘
                         │
                         ▼
                 ┌───────────────┐
                 │ PostgreSQL    │
                 │               │
                 │ Products      │
                 │ Inventory     │
                 │ Invoices      │
                 │ Payments      │
                 │ Users         │
                 │ Stock Moves   │
                 └───────────────┘
```

## 2. Major Modules

1. Product Master
2. Inventory
3. Stock Receiving
4. POS
5. Invoice
6. Payment
7. Dashboard
8. Users/Roles
9. Suppliers
10. Purchases/Reorder
11. Reports
12. Offline/Synchronization
13. Multi-Mall

## 3. Transaction Flow

```text
SCAN
 ↓
PRODUCT LOOKUP
 ↓
CART
 ↓
INVOICE CALCULATION
 ↓
PAYMENT
 ↓
PAYMENT SUCCESS
 ↓
DATABASE TRANSACTION
 ├── Invoice
 ├── Payment
 ├── Inventory deduction
 └── STOCK_OUT
 ↓
PRINT
```

The invoice/payment/inventory update should be handled atomically where appropriate.

## 4. Stock Receiving Flow

```text
MANAGER
 ↓
SCAN BARCODE
 ↓
PRODUCT MASTER
 ↓
ENTER QUANTITY
 ↓
STOCK IN
 ↓
INVENTORY +
 ↓
STOCK_MOVEMENT
```

## 5. Dashboard Flow

```text
PostgreSQL
 ↓
Reporting Queries / Services
 ↓
Spring Boot API
 ↓
Angular Dashboard
```

Business metrics should not depend solely on client-side calculations.

## 6. Multi-Mall

```text
                COMPANY
                   │
        ┌──────────┼──────────┐
        ▼          ▼          ▼
      MALL-01    MALL-02    MALL-03
        │
   ┌────┼────┐
   ▼    ▼    ▼
Counter Counter Counter
```

Inventory and operational transactions must carry the appropriate mall context.

## 7. Offline Architecture

```text
                 INTERNET
                    │
             Central Backend
                    │
              PostgreSQL
                    ▲
                    │ Sync
                    │
            Local SQLite
                    │
               Angular POS
```

**Implemented in step 15 (local storage half).** The Electron shell owns a SQLite database at
`{userData}/retailos-local.db` and exposes it to the Angular renderer through a narrow, typed
`contextBridge` API — no SQL crosses that boundary. With the backend unreachable the till still
resolves barcodes from a mirrored catalogue, takes CASH, CARD and UPI payment, records the sale
durably in one local transaction, and prints the receipt.

Two families of table, and which family a table belongs to is the whole correctness story:

- **Device-owned** (`local_sale`, `local_sale_item`, `local_payment`, `device`,
  `local_sequence`) — written only on the till, never overwritten by anything pulled from the
  server. These are financial records.
- **Server-owned mirrors** (`mirror_product`, `mirror_mall`, `mirror_user`,
  `mirror_inventory`) plus a generic `http_cache` — replaceable copies. PostgreSQL remains the
  source of truth; nothing the till caches is ever authoritative.

Inventory is deliberately **not** deducted on the till (ADR-013): the server deducts at sync,
through the transaction that already does it online, so there is exactly one deduction path.

**Synchronization is still deferred — it is step 16.** A sale taken offline is queued and visible
on the pending-sales screen; nothing transmits it yet, and the queue has no drain.
