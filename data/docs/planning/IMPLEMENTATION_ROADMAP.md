# Implementation Roadmap

The POC is complete. Production implementation proceeds incrementally.

## Phase 0 — Existing POC
Status: COMPLETE

Barcode → Cart → Payment → Print.

## Step 01 — Product Master
Build:
- product entity
- category foundation
- CRUD
- barcode lookup
- PostgreSQL persistence
- Angular product administration UI

Deliverable:
POS can retrieve real products instead of static Angular data.

## Step 02 — Inventory Foundation
Build:
- inventory table
- mall relation
- quantity
- reorder level
- inventory queries
- stock movement foundation

## Step 03 — Stock Receiving
Build:
- receiving UI
- barcode lookup
- quantity entry
- supplier/reference
- STOCK_IN
- manager authorization

## Step 04 — POS → Real Product API
Replace static dummy product lookup with backend barcode lookup.

Preserve the existing POS UI and behavior.

## Step 05 — Invoice Persistence
Persist invoice header/items.

## Step 06 — Payment Persistence
Persist cash/card/UPI payment records and statuses.

## Step 07 — Sale → Inventory Update
On successful payment:
- persist sale
- reduce inventory
- create STOCK_OUT
- keep transaction consistent

Do not reject sale for insufficient recorded stock.

## Step 08 — Admin Dashboard
Build sales, inventory, category and date-range reporting.

## Step 09 — Users + Roles
Implement:
- ADMIN
- MALL_ADMIN
- MANAGER
- BILLING_STAFF

## Step 10 — Suppliers
Supplier master and supplier references.

## Step 11 — Purchase / Reorder
Reorder recommendations and purchase workflow.

## Step 12 — Card Integration
Integrate actual supported terminal/provider.

## Step 13 — UPI Dynamic QR
Integrate a real payment provider capable of transaction-specific UPI QR and status confirmation.

## Step 14 — Reports
Operational and management reports.

## Step 15 — Offline SQLite
Local POS database.

## Step 16 — Synchronization
Reliable synchronization with central PostgreSQL.

## Step 17 — Multi-Mall Hardening
Strengthen mall isolation and operational controls.

## Step 18 — Production Hardening
Security, monitoring, backups, recovery, performance, deployment and operational readiness.

## Development Rule

Only one step should be actively implemented at a time.

Each step follows:

```text
Requirement
 ↓
Spec
 ↓
Plan
 ↓
Implementation
 ↓
Tests
 ↓
Regression
 ↓
Review
 ↓
Next step
```
