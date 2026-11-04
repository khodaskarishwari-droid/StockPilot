# Architecture and design decisions

## Request lifecycle
1. Browser submits a form or requests a page.
2. Flask blueprint receives the request and applies login protection where required.
3. Route validates HTTP input and calls a service for business operations.
4. Service enforces inventory rules and uses SQLAlchemy session operations.
5. Transaction commits only when the operation succeeds; exceptions roll back sales.
6. Route returns a rendered template, redirect/flash message or JSON response.

## Key invariants
- SKU is unique.
- Product quantity and reorder level cannot be negative.
- Sale item quantity must be positive.
- A sale cannot reduce stock below zero.
- A multi-line sale commits as one unit; a validation error rolls the transaction back.
- Inventory movements are recorded for opening stock, sales and manual movements.

## Reorder heuristic
Let `d` be average units sold per day, `L` supplier lead time in days and `S` safety days.

`SafetyStock = round(d × S)`

`ReorderPoint = round(d × L) + SafetyStock`

`TargetStock = round(d × (L + S) × 2)`

`SuggestedOrder = max(0, TargetStock − CurrentStock)`

This is deterministic, inspectable business logic. It is not a fitted predictive model and does not learn from data.

## Technology trade-offs
- Flask was selected for its small footprint and explicit routing; Django offers more built-in modules but is heavier for this focused MVP.
- SQLite removes local infrastructure setup; PostgreSQL is more appropriate for concurrent production usage.
- SQLAlchemy provides relationships and transaction management while keeping database operations maintainable.
- Server-rendered Jinja templates keep deployment simple; a separate React frontend could be considered if a richer client application is required.
