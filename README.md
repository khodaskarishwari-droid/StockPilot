# StockPilot — Smart Inventory & Demand Intelligence

StockPilot is a full-stack Python application for small retailers. It brings product records, supplier lead times, stock movements, sales, low-stock monitoring and transparent reorder guidance into one workspace.

> **Project status:** Functional MVP implementation. This repository is a learning and internship project, not a certified production inventory platform. Review the limitations below before real business use.

## 1. Problem and objectives

Small retailers may track inventory manually and discover stock shortages only after products run out. StockPilot provides a consistent product catalogue, an auditable stock movement history, sales-driven quantity updates and explainable reorder heuristics.

Objectives:
- Maintain product and supplier records.
- Record stock received and stock adjustments.
- Record multi-item sales while keeping stock consistent.
- Surface low-stock products.
- Summarize sales and product movement.
- Explain reorder advice using visible assumptions rather than claiming opaque AI predictions.

## 2. Features

- User registration, login, password hashing and protected workspace pages.
- Dashboard KPIs, low-stock watchlist, top products and recent sales.
- Product CRUD, unique SKU, supplier assignment and server-side validation.
- Supplier creation and deletion safeguards.
- Stock-in and stock-out adjustments with an inventory audit trail.
- Multi-line sales with stock checks and a single database transaction.
- Reorder advice based on demand, supplier lead time and safety stock.
- Inventory CSV export and authenticated JSON endpoints.
- Responsive HTML/CSS/Bootstrap interface and Plotly sales chart.
- pytest suite using a separate temporary SQLite database.

## 3. Technology choices

| Technology | Why it is used | Trade-off |
|---|---|---|
| Python | Main language; readable business logic and strong ecosystem | Runtime performance is lower than compiled languages for some workloads |
| Flask | Small, explicit web framework suited to a modular MVP | Extensions and architecture choices must be assembled deliberately |
| SQLAlchemy | Relational ORM, relationships and transaction support | ORM behavior and generated SQL still need understanding |
| SQLite | Zero-service local setup for a deadline-friendly demo | Limited concurrent-write throughput; PostgreSQL is preferable for multi-user production |
| Flask-Login | Session-based authentication integration | Does not by itself provide full account recovery or enterprise identity features |
| Flask-WTF CSRF | CSRF protection for form submissions | API clients need a separately designed authentication/CSRF strategy |
| Pandas / Plotly | Data analysis and interactive chart ecosystem | Current MVP uses SQL aggregates and Plotly; broader Pandas pipelines can be added as data volume grows |
| pytest | Isolated automated tests | Tests do not replace manual usability/security review |

## 4. Architecture

```mermaid
flowchart TD
  U[Browser / Store operator] --> T[Flask routes and templates]
  T --> A[Authentication and validation]
  T --> S[Business services]
  S --> I[Inventory service]
  S --> R[Analytics and reorder service]
  I --> O[SQLAlchemy ORM]
  R --> O
  O --> D[(SQLite / PostgreSQL-compatible database)]
  T --> API[JSON API endpoints]
```

The application factory configures extensions and registers blueprints. Routes handle HTTP concerns; services implement inventory and sales rules; SQLAlchemy models represent relational data.

## 5. Data model

```mermaid
erDiagram
  USER ||--o{ SALE : creates
  USER ||--o{ INVENTORY_TRANSACTION : records
  SUPPLIER ||--o{ PRODUCT : supplies
  PRODUCT ||--o{ SALE_ITEM : appears_in
  SALE ||--|{ SALE_ITEM : contains
  PRODUCT ||--o{ INVENTORY_TRANSACTION : tracks
  USER { int id PK string name string email }
  SUPPLIER { int id PK string name int lead_time_days }
  PRODUCT { int id PK string sku string name int quantity int reorder_level int supplier_id FK }
  SALE { int id PK string reference datetime sold_at decimal total int created_by FK }
  SALE_ITEM { int id PK int sale_id FK int product_id FK int quantity decimal unit_price }
  INVENTORY_TRANSACTION { int id PK int product_id FK string transaction_type int quantity_change int user_id FK }
```

## 6. Project structure

```text
StockPilot/
├── app/
│   ├── __init__.py              # application factory
│   ├── extensions.py            # database, login, CSRF
│   ├── models.py                # relational models
│   ├── routes/                  # auth, dashboard, products, suppliers, operations
│   ├── services/                # inventory and analytics business logic
│   ├── templates/               # Jinja pages
│   └── static/                  # CSS and JavaScript
├── docs/                        # architecture, API, test report, interview guide
├── scripts/                     # database and demo-data scripts
├── tests/                       # pytest suite
├── config.py
├── run.py
├── requirements.txt
└── README.md
```

## 7. Windows setup (VS Code / PowerShell)

Install Python 3.11 or newer, then extract the ZIP and open the `StockPilot` folder in VS Code.

```powershell
py --version
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
python scripts\init_db.py
python scripts\seed_demo.py
python run.py
```

Open `http://127.0.0.1:5000`.

Demo account (only when using the seeded local database):
- Email: `demo@stockpilot.local`
- Password: `DemoStockPilot!23`

**Change or remove this demo account before any public deployment.** Change `SECRET_KEY` in `.env` to a long random secret. Never commit `.env`.

If PowerShell blocks virtual-environment activation, use Command Prompt and run `.venv\Scripts\activate.bat`, or ask your administrator about the machine's execution policy rather than changing it blindly.

## 8. Database configuration

Default database is SQLite, created at `instance/stockpilot.db`. To use PostgreSQL, install a PostgreSQL DBAPI driver such as `psycopg[binary]`, then set a valid SQLAlchemy `DATABASE_URL` in `.env`. The models use SQLAlchemy and are intended to be portable, but PostgreSQL migration and concurrency behavior have not been validated in this MVP.

## 9. Run tests

```powershell
pytest -v
```

Tests use a temporary database and do not use the demo database. Review `docs/TEST_REPORT.md` for the verification status recorded during project preparation.

## 10. API endpoints

All endpoints below require a logged-in session. JSON responses are intended for same-origin application integrations in this MVP.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Public health check |
| GET | `/api/v1/products` | Product catalogue JSON |
| GET | `/api/v1/summary` | Dashboard KPI summary |

The browser-facing operations are available through `/products/`, `/suppliers/`, `/inventory`, `/sales`, and `/analytics`.

## 11. Reorder logic and assumptions

The recommendation is a transparent heuristic, not machine learning.

- Average daily demand = units sold during the baseline window / 30 days.
- Safety stock = average daily demand × safety days (default 3).
- Reorder point = average daily demand × supplier lead time + safety stock.
- Suggested target quantity = average daily demand × (lead time + safety days) × 2.
- Suggested order quantity = max(0, target quantity − current stock).
- Estimated days until stockout = current stock / average daily demand, when demand is positive.

The current route uses a 30-day baseline from all recorded sales (the sales table has no explicit user-selected date range yet). Products with no sales history have zero estimated demand and are labelled as insufficient history for stockout estimation. Retailers should validate the assumptions, supplier lead time and seasonality before ordering.

## 12. Security notes

Passwords are hashed using Werkzeug. Authenticated pages require a login session. Forms include CSRF tokens. Values are validated on the server and ORM operations are used rather than string-built SQL. The default development secret is not suitable for deployment; configure a unique environment secret. This MVP does not yet include rate limiting, password reset, email verification, role-based access, audit-log tamper protection or a formal security assessment.

## 13. Evidence and screenshots

Capture screenshots from your own running application (do not use mockups as evidence):
1. Dashboard with seeded data.
2. Product catalogue and add/edit form.
3. Supplier directory.
4. Inventory movement form and history.
5. Successful sale and resulting stock deduction.
6. Analytics/reorder explanation.
7. Terminal showing actual pytest output.

Store these in `docs/screenshots/` and update this README with their relative paths if the submission portal accepts images.

## 14. Limitations and future work

- Current analytics baseline is a simple 30-day heuristic; it is not seasonality-aware.
- Purchase orders and goods-received-note workflows are not separate entities yet; stock-in is recorded as a movement.
- No role-based permissions, multi-store tenancy, tax/invoice engine, barcode scanning or payment integration.
- Concurrency-sensitive stock reservation should be hardened with row locking and database-specific tests before production use.
- Add Alembic migrations, PostgreSQL integration tests, API token/OAuth strategy, pagination, rate limiting, observability and deployment CI/CD before real commercial use.

## 15. Task 3 evidence checklist

- [x] Problem and objective documented.
- [x] Requirements and core modules described.
- [x] Architecture and ER diagrams included.
- [x] Technology choices and trade-offs explained.
- [x] Modular implementation and integration created.
- [x] Automated test suite provided.
- [ ] Run tests on the submission machine and attach actual output.
- [ ] Capture screenshots of the running application.
- [ ] Review mentor feedback and record changes.
- [ ] Prepare a live demonstration and explain design decisions.
