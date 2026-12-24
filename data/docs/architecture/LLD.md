# Low-Level Design (LLD)
# Retail POS & Inventory Management System

## 1. Angular Layers

```text
Page
 ↓
Component
 ↓
Feature Service
 ↓
HTTP API
```

Suggested structure:

```text
src/app/
├── core/
├── shared/
└── features/
    ├── pos/
    ├── products/
    ├── inventory/
    ├── payments/
    ├── invoices/
    ├── dashboard/
    ├── users/
    ├── suppliers/
    ├── purchases/
    └── malls/
```

## 2. POS Components

```text
pos-page
├── barcode-scanner
├── invoice-items
├── bill-summary
├── payment
└── invoice-print
```

## 3. Spring Boot Layers

```text
Controller
   ↓
Service
   ↓
Repository
   ↓
PostgreSQL
```

DTOs should separate API contracts from persistence models where appropriate.

## 4. Product Domain

Product fields:

- id
- barcode
- sku
- name
- category_id/category
- selling_price
- gst_percentage
- unit
- active
- created_at
- updated_at

Barcode should be uniquely indexed.

## 5. Inventory Domain

Inventory fields:

- id
- product_id
- mall_id
- quantity
- reorder_level
- updated_at

Unique constraint:

```text
(product_id, mall_id)
```

## 6. Stock Movement Domain

Fields:

- id
- product_id
- mall_id
- movement_type
- quantity
- reference_type
- reference_id
- user_id
- created_at

## 7. Invoice Domain

Invoice header:

- id
- invoice_number
- mall_id
- counter_id
- cashier_user_id
- subtotal
- gst_amount
- total_amount
- status
- created_at

Invoice item:

- id
- invoice_id
- product_id
- barcode_snapshot
- product_name_snapshot
- unit_price
- gst_percentage
- quantity
- line_total

Snapshot fields are retained so historical invoices remain accurate if Product Master changes later.

## 8. Payment Domain

Fields:

- id
- invoice_id
- payment_mode
- amount
- status
- transaction_reference
- provider_reference
- created_at
- completed_at

## 9. Sale Completion Transaction

Pseudo-flow:

```text
begin transaction

create/update payment intent
process/confirm payment

if payment != SUCCESS:
    rollback sale completion

create invoice
create invoice items
update inventory quantity
create STOCK_OUT movement
mark invoice PAID

commit
```

External payment provider calls should be designed carefully because database transactions cannot automatically roll back an external payment.

Use idempotency/reference keys for retry safety.

## 10. Stock Receiving Transaction

```text
begin transaction

validate product
create receiving record if applicable
increase inventory
create STOCK_IN movement

commit
```

## 11. Negative Inventory

Negative inventory is permitted by business rule.

Example:

```text
Recorded quantity = 2
Sale quantity = 5
Result = -3
```

The system records the sale and exposes the discrepancy.

## 12. Concurrency

Inventory updates must use appropriate database transaction/locking strategies so two counters selling the same product cannot corrupt the quantity.

Do not rely on Angular-side calculations for concurrency control.
