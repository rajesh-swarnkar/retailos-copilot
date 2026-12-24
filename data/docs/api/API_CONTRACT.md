# API Contract — Initial Production Boundary

These are proposed contracts for implementation. They are not a command to implement every endpoint immediately.

## Product

### GET /api/products/barcode/{barcode}

Returns the active product associated with a barcode.

Success:
```json
{
  "id": 1,
  "barcode": "890123456",
  "sku": "SHIRT-001",
  "name": "Cotton Shirt",
  "category": "Clothes",
  "sellingPrice": 999.00,
  "gstPercentage": 5.0,
  "unit": "PCS"
}
```

404:
Product not found.

## Inventory

### GET /api/inventory

Returns inventory for the authorized mall context.

### GET /api/inventory/{productId}

Returns product inventory for the authorized mall.

## Stock Receiving

### POST /api/inventory/receipts

Receives stock.

Example:

```json
{
  "productId": 1,
  "quantity": 20,
  "supplierId": 5,
  "reference": "GRN-001"
}
```

## Sale

### POST /api/sales

Creates/completes a sale according to the payment workflow.

The final implementation must ensure successful payment, invoice persistence, inventory movement and stock-out recording are consistent.

## Payment

### POST /api/payments

Creates a payment request.

### GET /api/payments/{id}

Returns payment status.

For UPI, the response may contain a transaction-specific QR payload/reference.

## Dashboard

### GET /api/dashboard/sales

Supports date filters.

### GET /api/dashboard/inventory

Returns inventory summary.

### GET /api/dashboard/reorder

Returns reorder candidates.

## Reports (Step 14)

Read-only. Every endpoint takes `mallId` (required), `from`/`to` (ISO dates, inclusive, default
today), `page` (0), `size` (25, max 200) and `format` (`json` default, or `csv`). With
`format=csv` the response is `text/csv` with a `Content-Disposition` filename and paging is
ignored; a range holding more than 50,000 rows is refused with 400. Ranges longer than 366 days,
`from` after `to`, and unknown enum values are 400; a mall the caller may not access is 403; an
unknown mall is 404.

### GET /api/reports/sales

ADMIN, MALL_ADMIN. One row per COMPLETED invoice, newest first, optional `paymentMode` filter.
Returns `rows`, `summary` (invoice count, subtotal, GST, total, totals by mode) and `gstSummary`.

### GET /api/reports/gst

ADMIN, MALL_ADMIN. Taxable value, GST and invoice count grouped by the invoice header GST rate.

### GET /api/reports/products

ADMIN, MALL_ADMIN, MANAGER. Quantity and value sold per product; `sort` = `amount` (default) or
`quantity`, optional `category` filter. A null category reports as `Uncategorized`.

### GET /api/reports/stock-movements

ADMIN, MALL_ADMIN, MANAGER. The stock audit trail: product, type, quantity change, resulting
quantity, reference, user and supplier. Optional `type` and `productId` filters. Resulting
quantities are returned as recorded, negatives included.

### GET /api/reports/payments

ADMIN, MALL_ADMIN. Every payment attempt in the range, FAILED and CANCELLED included. Optional
`mode` and `status` filters. Card data is limited to network and last4.

## API Rules

- Validate all inputs server-side.
- Enforce authorization server-side.
- Do not trust totals sent by the client.
- Recalculate monetary totals on the backend.
- Use idempotency for retry-sensitive operations.

## Payments — Card (step 12) and UPI (step 13)

All endpoints require a valid JWT. Errors use `ErrorResponse { message, status, fieldErrors }`.
Card- and UPI-taking endpoints are open to ADMIN, MALL_ADMIN, MANAGER and BILLING_STAFF, and are
mall-guarded. For endpoints addressing an existing payment the mall is taken from the **stored
payment**, never a request field.

| Method | Path | Purpose |
|---|---|---|
| POST | `/api/payments/card` | Begin a card authorization → `PROCESSING` |
| POST | `/api/payments/card/{id}/confirm` | Approval code from the terminal slip → `SUCCESS` |
| POST | `/api/payments/card/{id}/decline` | Acquirer declined → `FAILED` |
| POST | `/api/payments/card/{id}/cancel` | Abandoned → `CANCELLED` |
| POST | `/api/payments/upi` | Generate the transaction-specific QR → `PROCESSING` |
| POST | `/api/payments/upi/{id}/confirm` | 12-digit UTR from the customer → `SUCCESS` |
| POST | `/api/payments/upi/{id}/fail` | Payment not completed → `FAILED` |
| POST | `/api/payments/upi/{id}/cancel` | Abandoned → `CANCELLED` |
| GET | `/api/payments/{id}` | Read one payment (any authenticated role) |
| GET | `/api/payments/unlinked?mallId=` | Successful payments with no invoice (ADMIN / MALL_ADMIN) |

**Initiate** (card and UPI share a request shape):

```json
{ "mallId": 1, "amount": 1499.50, "invoiceNumber": "INV-...", "idempotencyKey": "<uuid>" }
```

`idempotencyKey` is required. A replayed initiate returns the existing payment rather than taking
the customer's money twice.

`POST /api/payments/upi` responds `201` with `status: "PROCESSING"` plus `upiUri` and `qrImage`
(a PNG data URI). Both are transient — derived per call, never persisted. **It never returns
`SUCCESS`**: a displayed QR is not a payment (CLAUDE.md §16).

**Confirm** — card: `{ "approvalCode": "004512", "cardNetwork": "VISA", "cardLast4": "1234" }`;
UPI: `{ "utr": "412345678901", "customerVpa": "customer@okaxis" }`. Only `approvalCode` / `utr`
are required.

Errors: `400` validation · `403` wrong mall · `404` not found · `409` already terminal, wrong
payment mode for the endpoint, already linked, or amount ≠ invoice total · `502` provider failure.

### `POST /api/invoices` — modified

`InvoiceRequest` gains an **optional** `paymentId`.

- Omitted (CASH): the backend creates the payment inline. Byte-identical to pre-step-12 behaviour.
- Supplied (CARD/UPI): that payment is linked after asserting it is `SUCCESS`, unlinked, same
  mall, same payment mode and same amount (compared at paise).

A CARD or UPI invoice submitted **without** a `paymentId` is rejected: those modes must be taken
through their own flow first.
