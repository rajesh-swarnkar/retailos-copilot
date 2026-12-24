# Software Requirements Specification (SRS)
# Retail POS & Inventory Management System

## 1. Purpose

This document defines the functional and non-functional requirements for a multi-mall retail POS and inventory management system.

The system is intended for retail businesses selling products such as jewellery, clothes, caps, belts, accessories, and other merchandise.

The existing POC is already complete and must not be recreated or removed.

## 2. POC Baseline

The existing POC provides:

- Barcode scanner input
- Static/dummy product lookup
- Add products to cart
- Quantity handling
- GST calculation
- Invoice total calculation
- Payment selection
- Payment completion flow
- Invoice printing

Production development must incrementally replace dummy data with real backend data.

## 3. Technology

Frontend:
- Angular
- TypeScript
- HTML
- SCSS

Backend:
- Java 21
- Spring Boot

Primary database:
- PostgreSQL

Future offline database:
- SQLite

Communication:
- REST APIs

## 4. Actors

### ADMIN
System-wide administration and reporting.

### MALL_ADMIN
Administration for an assigned mall.

### MANAGER
Operational management including inventory and stock receiving.

### BILLING_STAFF
POS billing, payment and invoice operations.

## 5. Core Business Concepts

### Product Master
Defines what a product is:
- Barcode
- SKU
- Name
- Category
- Selling price
- GST
- Unit
- Active status

### Inventory
Tracks stock for a product at a particular mall:
- Product
- Mall
- Quantity
- Reorder level

### Stock Movement
Auditable record of inventory changes:
- STOCK_IN
- STOCK_OUT
- ADJUSTMENT
- DAMAGE
- RETURN

### Invoice
Represents a completed or in-progress sale.

### Payment
Represents how an invoice was paid.

## 6. POS Requirements

1. Billing staff can scan a barcode.
2. The system looks up the product from Product Master.
3. A valid product can be added to the cart.
4. Quantity can be increased/decreased.
5. GST and totals are calculated.
6. Payment can be selected.
7. Payment status is persisted.
8. On successful payment, the sale is completed.
9. Inventory is reduced after successful sale.
10. A STOCK_OUT movement is recorded.
11. The invoice is persisted.
12. The invoice can be printed.

### Inventory availability rule

The POS must NOT reject a sale merely because recorded inventory is insufficient.

If the customer physically presents the product, the cashier may complete the sale.

Inventory may therefore become zero or negative.

Negative inventory must be visible as a stock discrepancy for management.

## 7. Stock Receiving Requirements

1. Manager can open Stock Receiving.
2. Manager scans product barcode.
3. System identifies the Product Master record.
4. Manager enters received quantity.
5. Manager optionally selects/records supplier information.
6. System increases inventory for the selected mall.
7. System records STOCK_IN movement.
8. User and timestamp are recorded.

## 8. Payment Requirements

Supported modes:

- CASH
- CARD
- UPI

Payment states:

- INITIATED
- PROCESSING
- SUCCESS
- FAILED
- CANCELLED

### Cash
Record successful cash payment.

### Card
Provide payment integration boundary for a card terminal/provider.

### UPI
Generate a transaction-specific dynamic QR for the invoice amount.

The production system must not claim a payment is successful merely because a QR was displayed.

Payment success must be confirmed by the payment provider/integration.

## 9. Dashboard Requirements

Admin/Mall Admin dashboard should support:

- Today's sales
- Transaction count
- Weekly sales
- Monthly sales
- Custom date range
- Cash/Card/UPI totals
- Category-wise sales
- Current inventory
- Low stock products
- Out-of-stock products
- Negative stock products
- Reorder candidates

## 10. Multi-Mall Requirements

Every mall-owned operational record must be associated with a mall.

Stock must be isolated by mall.

Mall A inventory must never appear as Mall B inventory.

The architecture must support adding more malls without redesigning the core domain.

## 11. Authentication and Authorization

Authentication is required before production deployment.

Backend authorization must enforce role permissions.

Frontend visibility alone is not authorization.

## 12. Offline Requirements

Offline support is a later phase.

The future design must support:

- POS operation during internet outage
- Local transaction storage
- Retry
- Idempotent synchronization
- Conflict handling
- Auditability
- Central PostgreSQL as source of truth

## 13. Non-Functional Requirements

### Reliability
A successful sale must not leave payment, invoice and inventory in an inconsistent state.

### Performance
Barcode lookup and cart operations should feel immediate at the POS.

### Security
- Passwords must be securely hashed.
- Authorization must be server-side.
- Sensitive payment information must not be stored unnecessarily.
- Secrets must not be committed to source control.

### Auditability
Inventory and payment changes must be traceable to user, time and reference.

### Maintainability
Frontend must use feature-based architecture.
Backend must use clear controller/service/repository boundaries.

### Scalability
The system should support multiple malls and multiple counters.

## 14. Out of Scope for Initial Implementation

- Real payment-provider certification
- Full offline synchronization
- Multi-region deployment
- Advanced accounting integration
- Automated purchasing from suppliers

These may be added later.
