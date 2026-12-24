# Architecture Decisions

## ADR-001 — Product Master and Inventory are separate

Decision:
Keep Product Master separate from Inventory.

Reason:
Product Master defines product identity and commercial attributes.
Inventory defines quantity by mall.

## ADR-002 — POS does not block on insufficient recorded stock

Decision:
Allow the sale when the product is physically presented and identified.

Reason:
The POS is the transaction system, while inventory is also an operational tracking system. Recorded quantity can lag physical reality.

Consequence:
Negative inventory is possible and must be visible for reconciliation.

## ADR-003 — PostgreSQL is the central source of truth

Decision:
Use PostgreSQL for the online central database.

Reason:
The system must support multiple counters and multiple malls.

## ADR-004 — Offline is a later phase

Decision:
Do not implement synchronization before the online transaction model is stable.

Reason:
Offline synchronization introduces idempotency, conflict and retry complexity.

Status (step 15):
The condition is met — steps 01-14 are complete — so **local storage** is now implemented and the
till can bill through an outage. **Synchronization remains deferred to step 16.** A sale taken
offline is recorded durably on the device and queued; nothing transmits it yet.

## ADR-005 — Preserve the POC

Decision:
Production development evolves the POC rather than rewriting it.

Reason:
The POC has already validated barcode, invoice, payment and printing behavior.

## ADR-006 — Payment acceptance sits behind a provider port

Decision:
`PaymentProvider` (initiate / confirm / decline / cancel, plus `mode()`) is the single boundary
through which money is taken. `PaymentService` owns the lifecycle and persistence; a provider
only reports what its acceptance method observed.

Reason:
The SRS asks for "a payment integration boundary for a card terminal/provider" — a boundary, not
a named vendor. A PineLabs/Ezetap card adapter or a Razorpay/PhonePe UPI webhook adapter is added
later by writing one class and setting a config property, with no change to the POS, the REST
contract, or the schema. Introduced card-only in step 12 and generalised in step 13, when the
second mode proved the four operations were already mode-agnostic.

## ADR-007 — Ship honest adapters, never a simulator

Decision:
The two shipped adapters describe what actually happens at an Indian retail counter:
`ManualTerminalCardProvider` (card swiped on the bank's own standalone terminal, cashier keys in
the printed approval code) and `MerchantVpaUpiProvider` (QR paid straight into the merchant's
bank account, cashier keys in the customer's UTR). No simulated or fake provider exists.

Reason:
CLAUDE.md §16 forbids faking payment integration in production. Both adapters record real money
movement evidenced by a real, externally issued reference; neither claims to have spoken to a
gateway it has never spoken to, and neither ever manufactures that reference. A `@Profile`-guarded
simulator would be a footgun whose only benefit — exercising FAILED/CANCELLED in tests — is fully
achieved by mocking the port instead.

## ADR-008 — Payment before sale, for CARD and UPI

Decision:
Card and UPI payments are created standalone and linked to an invoice only after they reach
SUCCESS. `payments.invoice_id` is nullable and `InvoiceRequest.paymentId` carries the link. CASH
keeps its original single-call path, creating its payment inline.

Reason:
CLAUDE.md §13 requires that a failed payment must not complete the sale. A declined card or an
abandoned UPI payment therefore leaves an auditable record but no invoice and no stock movement.
Keeping `paymentId` optional is what preserves the POC: a cash sale emits the identical request
body it always has.

## ADR-009 — A displayed QR is not a payment

Decision:
Generating a UPI QR moves the payment to PROCESSING and never to SUCCESS. Only an explicit
confirmation carrying the customer's 12-digit UTR completes the sale. This is enforced in the
provider, in the service, and independently by a database CHECK
(`ck_payments_upi_success_has_utr`).

Reason:
CLAUDE.md §16 states it directly: "the system must not mark UPI as successful merely because a
QR was displayed." Enforcing it in three places means no future code path can quietly regress it.

## ADR-010 — The UPI QR is generated server-side

Decision:
The `upi://` intent URI and its QR image are built by the backend (ZXing) and returned as a data
URI. This is the one new dependency either payment step introduced.

Reason:
Primarily a security property: the QR carries the amount the customer will pay, so letting the
client encode it would let a tampered or buggy front end display a QR for an amount other than
the bill. It also keeps the Angular app dependency-free. QR encoding (Reed–Solomon plus data
masking) is not something to hand-roll in a payments path.

## ADR-011 — Legacy payment rows are grandfathered, never backfilled

Decision:
The constraints requiring an approval code on a successful card payment, and a UTR on a
successful UPI payment, are added `NOT VALID`. Rows predating those steps keep their null values.

Reason:
Those payments really were recorded with no verification — that is the defect the steps fix.
Backfilling a placeholder approval code or UTR would invent a reference no acquirer or bank ever
issued, which is exactly the fabrication CLAUDE.md §16 forbids, and would make the
settlement-reconciliation story a lie. The legacy rows stay honestly incomplete.

Note: `NOT VALID` skips existing rows at creation time but still checks any row a later `UPDATE`
touches, so any backfill `UPDATE` in the same migration must run *before* the constraint is added.

## ADR-012 — The UPI QR is exempt from the Glass UI

Decision:
The QR renders on a fully opaque white tile, at least 240×240 px, with its quiet zone intact and
no backdrop-filter behind or over it. The surrounding panel keeps the glass treatment.

Reason:
Translucency and blur reduce the contrast a phone camera needs to lock onto the code. A QR that
will not scan is a broken feature, so this is a correctness requirement rather than a styling
preference — and it is recorded here so it does not read as drift from CLAUDE.md §9.

## ADR-011 — The offline UPI QR is built on the till, and what that costs

Decision:
When the backend is unreachable, the UPI intent URI and its QR are generated in the **Electron
main process** from the mall's mirrored payee, rather than by the server.

Reason:
`UpiQrService` generates the payload server-side deliberately, so that a tampered or buggy front
end cannot display a QR for an amount other than the bill. Offline there is no server to ask, so
this step knowingly relaxes that guarantee. It is accepted because refusing UPI during an outage
stops a large share of Indian retail trade.

Consequence — the exposure is bounded by four mitigations, all of which are load-bearing:

1. **The renderer never chooses the payee.** The URI is assembled in the main process from
   `mirror_mall`; the page supplies only the amount, the reference and the invoice number.
2. **The mirrored payee is the server's own resolved answer.** `GET /api/malls/{id}/upi` returns
   the *effective* account after the server has applied its "mall account, else application
   default" rule, so the till re-implements no fallback and cannot disagree about who is paid.
3. **A mall with no mirrored UPI account cannot take UPI offline at all.** Falling back to any
   other account could pay Mall A's customers into Mall B's bank (CLAUDE.md §20).
4. **Both implementations are pinned to one literal.** `UpiQrServiceParityTest` (Java) and
   `offline-upi-qr.test.js` (Node) assert the same exact URI, so the two encoders cannot drift.
   This matters more than it looks: `java.net.URLEncoder` emits `+` for a space and
   percent-encodes `!'()~`, where JavaScript's `encodeURIComponent` does neither.

CLAUDE.md §16 is **not** relaxed: a displayed QR still completes nothing. The sale is completed by
the cashier keying the 12-digit UTR — the same manual path `UpiConfirmationSource` documents as
the reason that rule never has to be bent.

## ADR-012 — Password hashes are never replicated to tills

Decision:
`mirror_user` carries identity and role only. Offline sign-in is checked against a **scrypt
verifier derived on the device at online login**, never against the server's BCrypt hash.

Reason:
Mirroring the password table to every counter would turn one stolen till into an offline cracking
corpus for every account in the mall. Deriving locally means the till holds a secret that is
useful only on that till.

Consequence:
An account can only sign in offline on a device where it has signed in online before, within a
14-day grace window measured from that last online authentication. A password changed or an
account deactivated on the server keeps working offline until the window closes or the device
reconnects — an unavoidable property of offline authentication, bounded by the window and by the
fact that the only offline privilege is taking a sale the server re-authorizes at sync.
An offline session issues **no JWT** and can transmit nothing.

## ADR-013 — Inventory is not deducted on the till

Decision:
An offline sale writes no local stock movement. Deduction and the STOCK_OUT record happen
server-side when the sale syncs, through the existing `InvoiceService.createInvoice` transaction.

Reason:
CLAUDE.md §12 means the POS never needs a stock figure in order to sell, so the till has no reason
to hold one. Keeping a single deduction path removes stock-conflict resolution from the sync design
entirely and makes double-deduction structurally impossible rather than merely unlikely.

Consequence:
`mirror_inventory` exists for display on inventory screens only and is explicitly a stale snapshot.
Recorded stock lags further behind physical stock during an outage than it does online — visible,
expected, and reconciled when the queue drains.

## ADR-014 — The till generates its own device code

Decision:
Each till mints a UUID on first launch and uses its first 8 hex characters to prefix offline
invoice numbers: `INV-A3F91C2D-000147`.

Reason:
A server-assigned code would make offline capability depend on a registration round trip — on
precisely the thing offline mode exists to survive. A till that had never reached the server could
not bill.

Consequence:
Collision is possible in principle and negligible in practice (8 hex characters is 4.3 billion
values across the tens of tills a chain runs). If one ever occurred, the server's
`uq_invoices_invoice_number` constraint catches it at sync and step 16 routes it to a human.
**A number is never renumbered** — it is printed on a customer's receipt.

## ADR-015 — The packaged app is served over a custom scheme, not file://

Decision:
The packaged Electron shell serves its bundle from a privileged `app://local` scheme rather than
loading `index.html` over `file://`.

Reason:
Three independent blockers, any one of them sufficient. `localStorage` on a `file://` page has an
opaque origin and is not reliably persisted — and `AuthService` keeps the session there, so
`file://` breaks sign-in itself. Angular's default `PathLocationStrategy` produces real paths that
resolve against the filesystem root over `file://`. And a real origin is what makes a meaningful
Content-Security-Policy and a secure context possible.

Consequence:
`protocol.handle` serves the bundle with a path-containment check and falls back to `index.html`
so client-side routes deep-link. `connect-src` in the CSP is the operational control: the renderer
may reach the backend and nothing else.
