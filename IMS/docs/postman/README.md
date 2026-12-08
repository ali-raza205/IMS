# IMS API – Postman collections for the front end

Two collections, one per screen. Each one walks the screen from start to finish: every request explains what the
screen does with it, who may do it, the fields and the errors to expect. The tests in each request check the response
and pass ids on to the next request, so a whole collection runs top to bottom.

| File | Screen |
|---|---|
| `IMS_Transactions.postman_collection.json` | Transactions: receipts, movements and approvals, district use and returns, stock |
| `IMS_Demands.postman_collection.json` | Demands: raise, refer, approve / rationalize, NDMA requests, issue, return requests |
| `IMS_test.postman_environment.json` | Server address, one login per role, password |
| `sample.jpg` | Image used by the picture / receipt upload example |

## Before you run

**Run against a test server only.** The collections create transactions and demands.

1. Import the two collections and the environment into Postman.
2. In the environment, set `base_url` (e.g. `http://127.0.0.1:8009`), one test login per role (`user_dg`,
   `user_warehouse`, `user_district`, `user_ndma`, `user_inspection`) and `password`.
3. Check the collection variables against your test data: `item` / `sub_cat` / `spec` (Boat / Fiberglass / 19 ft),
   `warehouse` (Lahore Warehouse, 1), `warehouse2` (Muzaffargarh Warehouse, 3) and `district` (Lahore district, 2).
4. Run a collection (Postman Runner, or `postman collection run <file> -e IMS_test.postman_environment.json --working-dir .`).

## Roles

| Login | Role | Sees and does |
|---|---|---|
| `user_dg` | DG PDMA (`master`) | Every location. Approves warehouse movements and returns; refers and decides demands; sends stock anywhere directly |
| `user_warehouse` | Storage location user at a **Warehouse** | Own warehouse. Movements wait for DG approval; issues approved demands |
| `user_district` | Storage location user at a **District** | Own district. Uses its stock freely (Dispatch with a purpose); returns stock; decides return requests |
| `user_ndma` | NDMA (`ndma`) | Only NDMA-owned stock and the demand lines requested from NDMA, which only NDMA decides |
| `user_inspection` | Inspection team (`inspection`) | Approves status changes |

`GET /api/auth/me/` (and `user` in the login response) gives `role`, `storage_location_id`, `storage_location_name`,
`storage_type_id` (1 District, 2 Warehouse), `can_approve_demands`, and:

- `user_kind`: `district`, `warehouse`, `pdma_admin`, `all_areas`, `ndma` or `inspection`. Choose screens by this,
  not by `role`: `role` is `location` for both districts and warehouses.
- `demands_go_to`: whose stock this login's demands ask for. `PDMA` for districts and warehouses (the DG PDMA
  approves them from warehouse stock); `NDMA` for the DG PDMA (NDMA approves from its stock); `null` for NDMA and
  inspection, who raise none.

Demand screens, by `user_kind`:

| `user_kind` | Raises | Approves |
|---|---|---|
| `district`, `warehouse` | "Demand to PDMA": `POST /api/demands/` (own storage location) | Nothing (a district decides return requests asked from it) |
| `pdma_admin` | "Request to NDMA": `POST /api/demands/` with `"request_to": 2` and a PDMA warehouse as `for_storage_location` | District and warehouse demands: `GET /api/demand-lines/?awaiting_my_decision=true` |
| `ndma` | Nothing | PDMA's requests: `GET /api/demand-lines/?awaiting_my_decision=true` |

The DG PDMA decides each line of a district or warehouse demand in one of these ways:

- Approve it from warehouse stock: `POST /api/demand-lines/<id>/approve/`. The giving warehouse then issues it.
- Refer it to NDMA: `POST /api/demand-lines/<id>/refer/` with `{"owner": 2}`. NDMA then decides it.
- Refer it to new procurement: `POST /api/demand-lines/<id>/refer/` with `{"procurement": true}`. The line stays
  pending with `for_procurement: true`, and the DG approves it once the procured stock is received in a warehouse.
- Reject it: `POST /api/demand-lines/<id>/reject/`.

Dispatch and receiving:

- The giving storage location dispatches approved stock with `POST /api/demand-lines/<id>/issue/`. Send
  `allocation`, `quantity`, `vehicle_no`, `driver_name`, `driver_contact` and optionally `dispatched_at`. A dispatch
  receipt photo can be added afterwards with `PATCH /api/transactions/<txn_id>/` (multipart, `receipt`).
- The movement has `receipt_status: "in_transit"`. The stock has left the sender but is not in the destination's
  stock yet.
- The destination lists what is on its way with `GET /api/transactions/?awaiting_my_receipt=true`.
- It records the receipt with `POST /api/transactions/<id>/receive/` (multipart). Send `received_quantity` (default:
  all), `collected_by`, `received_at`, `receiving_remarks` and `receiving_receipt` (photo). Only
  `received_quantity` enters its stock; less than dispatched is a transit shortage. A received movement can no
  longer be changed or deleted.
- All dispatches against demands: `GET /api/transactions/?demand_issue=true`. A demand's status is `in_transit`
  while everything has been dispatched but not all of it received.

## Things every screen needs

- `Authorization: Bearer <access>` from `POST /api/auth/login/` on every call.
- Errors: HTTP 400 `{"field": ["message"]}` next to the field; 403/404 `{"detail": "..."}`.
- Images (`picture`, `receipt`) are uploaded as multipart/form-data and fetched with the token
  (`/api/transactions/<id>/picture/`), then shown as a blob URL.
- Movements in `approval_status` **pending** count for nothing until approved; show a badge.
