# Test report

## Automated suite
Run from the project root:

```powershell
pytest -v
```

The test suite covers public health, login protection, login/dashboard rendering, weak-password registration rejection, prevention of negative stock, successful sale stock deduction, sale rollback on insufficient stock, and reorder-point explanation.

## Verification status

This report is a template until tests are executed in the target environment. Record the actual date, Python version, command, passed/failed count and full failure details after running. Do not claim a pass based on the presence of test files alone.

| Check | Status | Evidence |
|---|---|---|
| Dependency installation | Pending local verification | Terminal output |
| Database initialization | Pending local verification | Terminal output |
| Application startup | Pending local verification | Browser at localhost |
| Automated tests | Pending local verification | `pytest -v` output |
| Main user workflows | Pending manual verification | Screenshots/checklist |
