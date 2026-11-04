# API reference

All JSON endpoints except `/health` require an authenticated browser session.

## GET /health
Returns `{"status":"ok","service":"StockPilot"}`. Public service liveness endpoint.

## GET /api/v1/products
Returns product records with `id`, `sku`, `name`, `quantity`, `reorder_level` and `selling_price`.

## GET /api/v1/summary
Returns dashboard summary metrics: `product_count`, `units_in_stock`, `low_stock_count`, `revenue`, `sales_count`, and `inventory_value`.

The current MVP does not yet expose create/update/delete REST endpoints; those workflows are implemented as authenticated HTML form routes. API authentication, pagination, versioning guarantees and schema validation should be added before treating the API as a public integration contract.
