# Test Strategy

## 1. Regression Principle

The existing POC must continue to work during production development.

Required baseline:

- barcode scan
- product added
- quantity changes
- GST
- total
- payment selection
- payment completion
- invoice printing

## 2. Product Master Tests

- create product
- unique barcode
- unique SKU
- update product
- deactivate product
- barcode lookup
- unknown barcode

## 3. Inventory Tests

- initial stock
- stock by mall
- stock isolation between malls
- stock receiving
- stock movement creation
- negative inventory
- concurrent stock updates

## 4. POS Tests

- scan known barcode
- add product
- multiple products
- repeated product/quantity
- payment success
- payment failure
- invoice creation
- inventory deduction
- STOCK_OUT creation

## 5. Payment Tests

Cash:
- success
- invalid amount

Card:
- success
- failure
- provider reference

UPI:
- QR creation
- pending
- success
- failure
- retry

## 6. Authorization Tests

Verify each role can only perform authorized actions.

Never rely only on frontend route guards.

## 7. Dashboard Tests

- today's sales
- weekly sales
- monthly sales
- custom date range
- payment breakdown
- category breakdown
- low stock
- negative stock
- mall isolation

## 8. Integration Tests

At minimum test:

```text
Barcode
 → Product API
 → Cart
 → Payment
 → Invoice
 → Inventory
 → Stock Movement
```

## 9. Future Offline Tests

- offline sale
- local persistence
- reconnect
- synchronization
- duplicate prevention
- retry
- conflict
- idempotency
