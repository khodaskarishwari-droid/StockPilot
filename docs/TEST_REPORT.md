# StockPilot – Testing and Quality Assurance Report

## 1. Project Overview

StockPilot is a Flask-based inventory management application designed to manage products, suppliers, inventory transactions, sales, and business analytics.

This report documents the Testing and Quality Assurance activities performed as part of Task 4.

## 2. Testing Environment

| Component | Details |
|---|---|
| Application | StockPilot |
| Backend | Python, Flask |
| Database | SQLite, Flask-SQLAlchemy |
| Testing Framework | pytest |
| Coverage Tool | pytest-cov |
| Python Version | 3.15.0rc1 |
| Operating System | Windows |
| Testing Date | 16 December 2026 |

## 3. Testing Strategy

- Unit testing
- Integration testing
- Route and functional testing
- Input validation testing
- Error-handling testing
- Database transaction testing
- Browser-based system testing
- Code coverage analysis

## 4. Automated Testing Results

Command:

```powershell
python -m pytest -v
```

| Metric | Result |
|---|---:|
| Total tests | 70 |
| Passed | 70 |
| Failed | 0 |
| Execution time | 78.82 seconds |
| Status | PASS |

## 5. Code Coverage Analysis

Application coverage command:

```powershell
python -m pytest --cov=app --cov-report=term-missing
```

Latest verified results:

| Metric | Result |
|---|---:|
| Application statements | 444 |
| Covered statements | 444 |
| Missed statements | 0 |
| Application coverage | 100% |
| Automated tests passed | 70 |

All 11 application modules achieved 100% statement coverage.

### Full Project Coverage Note

A separate full-project coverage run using:

```powershell
python -m pytest --cov --cov-report=term-missing
```

reported:

- Total statements: 1,075
- Missed statements: 2
- Overall coverage: 99%

The two uncovered statements are intentional failure assertions in `tests/test_app.py`. All application modules achieved 100% coverage.

## 6. Functional and Validation Testing

| Test Scenario | Expected Result | Status |
|---|---|---|
| Login and dashboard access | Dashboard loads successfully | PASS |
| Required product fields | Empty fields rejected | PASS |
| Negative product quantity | Invalid quantity rejected | PASS |
| Negative cost price | Invalid price rejected | PASS |
| Negative reorder level | Invalid value rejected | PASS |
| Invalid supplier email | Browser validation rejects invalid email | PASS |
| Negative supplier lead time | Invalid value rejected | PASS |
| Supplier creation | Supplier saved successfully | PASS |
| Supplier deletion | Unlinked supplier deleted | PASS |
| Linked supplier deletion | Deletion prevented | PASS |
| Nonexistent supplier deletion | HTTP 404 returned | PASS |
| Insufficient stock sale | Sale rejected | PASS |
| Zero quantity sale | Sale rejected | PASS |
| Negative quantity sale | Sale rejected | PASS |
| Successful sale | Sale recorded and stock deducted | PASS |
| Reorder explanation | Calculation explanation displayed | PASS |
| Dashboard sales chart | Chart displayed with data | PASS |
| CSV export | File downloaded | PASS |

Note: Detailed CSV file-content inspection remains pending.

## 7. Database and Error Handling

Database transaction handling was tested for supplier creation and deletion.

The application uses rollback handling when database commits fail.

Automated tests also cover sales rollback and inventory-related business rules.

## 8. Performance and Usability

Manual observation indicated that application pages loaded and refreshed during testing.

Formal load testing and quantitative response-time benchmarking have not yet been performed.

## 9. Pending Manual Verification

- Inventory stock-in and stock-adjustment workflows.
- Detailed CSV content inspection.
- Formal performance benchmarking.
- Final screenshot collection.
- Final code review.

## 10. Final Conclusion

StockPilot successfully passed all 70 automated tests.

The application achieved 100% statement coverage across all 11 application modules, with zero missed application statements.

A separate full-project coverage run reported 99% coverage, with two intentional failure assertions uncovered in the test file.

The automated QA results are successful. Remaining manual verification activities are identified separately and must be completed before final submission.

**Final Automated QA Status: PASS**

**Automated Tests: 70/70 Passed**

**Application Code Coverage: 100%**