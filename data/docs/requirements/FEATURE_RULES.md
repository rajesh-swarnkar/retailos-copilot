# Feature Rules

## POS

- Product must exist in Product Master.
- Static products are POC-only.
- POS must not block a sale due to insufficient recorded stock.
- Payment success triggers sale completion.
- Successful sale updates inventory.
- Every inventory deduction creates STOCK_OUT.

## Inventory

- Inventory is mall-specific.
- Product Master and Inventory are separate domains.
- Inventory changes must be auditable.
- Negative inventory is allowed.

## Stock Receiving

- Manager can receive stock.
- Barcode identifies product.
- Quantity is explicitly entered.
- Receiving creates STOCK_IN.

## Payment

- Cash, Card and UPI are supported.
- Payment status is persisted.
- External payment success must be confirmed.
- Do not fake production payment success.

## Dashboard

- Metrics must be derived from backend data.
- Date ranges must be supported.
- Mall isolation applies to reporting.

## UI

- Existing Glass UI must be preserved.
- New screens must reuse established design tokens/components.
- Do not introduce unrelated visual styles.

## Code Changes

- Preserve working POC.
- Make small changes.
- Avoid unrelated refactoring.
- Test after each meaningful change.
