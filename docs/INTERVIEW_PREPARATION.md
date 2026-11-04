# StockPilot — Interview preparation

## 35 technical questions and concise answers

1. **What problem does StockPilot solve?** It centralizes product, supplier, stock and sales records, then surfaces low-stock and reorder guidance.
2. **Why Python?** Python offers readable business logic and a mature ecosystem for web development, data analysis and testing.
3. **Why Flask instead of Django?** Flask is lightweight and lets this focused project select only the extensions it needs. Django would be a strong alternative for a larger application needing built-in admin and broader conventions.
4. **Why not FastAPI?** FastAPI is excellent for API-first async/type-driven services. This MVP uses server-rendered pages and session auth, where Flask is straightforward.
5. **What is an application factory?** A function that creates and configures the Flask app, making tests and multiple configurations easier.
6. **Why blueprints?** They group related routes by feature and reduce a monolithic route file.
7. **What is ORM?** Object-relational mapping lets code work with database entities as Python objects while the ORM generates SQL.
8. **Why SQLAlchemy?** It supports relationships, constraints, query composition and transaction handling.
9. **Why SQLite?** It runs locally without a database server, reducing setup friction for a demo.
10. **When would PostgreSQL be better?** For multiple concurrent users, stronger operational tooling, server deployment and more demanding data workloads.
11. **What is a primary key?** A unique identifier for each row in a table.
12. **What is a foreign key?** A constraint linking a row to a referenced row in another table.
13. **Why separate Sale and SaleItem?** A sale can contain multiple products; the header and line items represent that one-to-many relationship without repeating sale-level data.
14. **What is normalization?** Organizing data to reduce duplication and update anomalies.
15. **Why store unit_price on SaleItem?** It preserves the price charged at sale time even if the product's current selling price later changes.
16. **What is a database transaction?** A group of database operations treated as one unit that commits together or rolls back.
17. **How does sale rollback work?** The service validates each line and commits once; an exception triggers session rollback so partial stock deductions are not saved.
18. **What is an inventory audit trail?** A history of quantity changes with type, time, user and note.
19. **Why prevent negative stock?** Negative stock indicates a sale or adjustment exceeded available inventory and would make records unreliable.
20. **What is server-side validation?** Checking submitted values on the server, because browser validation can be bypassed.
21. **What is password hashing?** A one-way, salted transformation used to verify passwords without storing plaintext.
22. **What is CSRF?** Cross-site request forgery; an attacker tricks a logged-in browser into submitting an unwanted request. CSRF tokens help protect form submissions.
23. **What is a REST API?** An HTTP interface exposing resources/operations with standard methods and status codes.
24. **What is HTTP 200?** The request succeeded. Other common codes include 201 created, 400 invalid request, 401 unauthenticated, 403 forbidden and 404 not found.
25. **What is unit testing?** Testing a small function or component in isolation.
26. **What is integration testing?** Testing components together, such as a route, service and test database.
27. **Why pytest?** It offers concise assertions, fixtures and a flexible testing ecosystem.
28. **Why use a separate test database?** To isolate tests from demo or real application data.
29. **How is reorder point calculated?** Average daily demand multiplied by supplier lead time, plus safety stock.
30. **Is the reorder engine machine learning?** No. It is an explainable deterministic heuristic. It does not train a model.
31. **What is safety stock?** A buffer quantity intended to reduce the risk of stockout during demand or delivery variability.
32. **What is lead time?** The elapsed time between placing a replenishment request and receiving stock.
33. **What are limitations of a 30-day average?** It can miss seasonality, promotions, trends and sudden demand shifts.
34. **Why use Decimal for money?** Decimal arithmetic avoids many binary floating-point rounding surprises in currency calculations.
35. **What would you improve next?** Add purchase orders, migrations, PostgreSQL concurrency tests, roles, pagination, API schema validation, rate limiting and CI/CD.

## 10 project-based interview questions

1. **Why did you choose this project?** I wanted to solve a practical business problem and apply Python backend, database and analytics skills in one coherent system.
2. **What makes it different from a basic CRUD app?** It includes transactional stock movement, an audit history, sales summaries and explainable reorder calculations.
3. **What was the most important design decision?** Centralizing stock-changing operations and treating multi-line sales as one database transaction.
4. **Why did you choose Flask?** It provides a small, explicit foundation and allowed me to structure routes, services and models around the project's needs.
5. **How do you prevent incorrect inventory?** Validate quantities, check available stock, commit sale changes together and record inventory movements.
6. **How does your recommendation work?** It uses average sales per day, supplier lead time and a configurable safety buffer; the page exposes the formula.
7. **What happens if there is no sales history?** Demand is treated as unknown/zero for the heuristic and stockout days are not estimated; a real buyer should supply domain knowledge.
8. **How did you test it?** I used pytest with a temporary database for auth, route access, stock boundaries, sales and recommendation calculations. I would report only the tests actually executed.
9. **What would you change for production?** PostgreSQL, migrations, concurrency-safe stock updates, roles, observability, backups, rate limiting and a security review.
10. **What did you learn?** The project connects HTTP routing, validation, ORM relationships, transaction boundaries, business rules, automated tests and user-facing explanations. Be prepared to name the parts you personally implemented and verified.

## Honest presentation checklist

- Explain one complete workflow: add product → receive stock → record sale → verify quantity → inspect audit history.
- Demonstrate an insufficient-stock sale and show that quantity remains unchanged.
- Explain the reorder formula with a real seeded product.
- Show actual pytest output; do not state all tests pass unless they did.
- Be honest that current advice is a heuristic, not machine learning.
