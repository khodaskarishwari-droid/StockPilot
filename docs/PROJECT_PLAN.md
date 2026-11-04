# Project plan and requirements

## Problem statement
Small retailers need a reliable way to understand what products they hold, how sales change stock, and which products may need replenishment. Manual records can become inconsistent and stock shortages may be noticed too late.

## Target users
- Primary: owner or store manager of a small retail shop.
- Secondary: staff member authorized to record sales and stock movements.

## Functional requirements
- FR-01: A user can register, sign in and sign out.
- FR-02: Authenticated users can create, search, edit and remove eligible products.
- FR-03: Users can maintain supplier contact and lead-time information.
- FR-04: Users can record stock received and stock adjustments.
- FR-05: Users can record multi-item sales.
- FR-06: A sale reduces stock and records inventory movements.
- FR-07: The system rejects invalid quantities and insufficient-stock sales.
- FR-08: Users can view low-stock alerts and product sales summaries.
- FR-09: Users can inspect reorder advice and its formula.
- FR-10: Users can export the current product inventory as CSV.

## Non-functional requirements
- NFR-01: The project should install and run locally without a paid service.
- NFR-02: Passwords must not be stored in plaintext.
- NFR-03: Form submissions must be CSRF-protected.
- NFR-04: Stock-changing operations must preserve non-negative stock.
- NFR-05: Sales with multiple items must commit or roll back as one unit.
- NFR-06: Code should be separated into routes, models, services and templates.
- NFR-07: Core business logic should have automated tests.
- NFR-08: The interface should adapt to mobile and desktop widths.

## Scope decisions
The MVP prioritizes inventory, sales and explainable reorder logic. A full purchase-order workflow, ML forecasting, multi-store tenancy, payment processing and production deployment pipeline are intentionally outside the first submission scope. They are documented as future work rather than presented as implemented features.
