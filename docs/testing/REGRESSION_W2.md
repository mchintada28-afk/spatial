## Regression Run

- **Branch:** `sp-w2-005-regression-tests`
- **HEAD commit:** `20d5668c507d7cb3a86b2a30b9e1f75d1da0fcdd`
- **Python:** 3.12.10
- **Date:** December 2, 2026
- **Working tree:** `test_app.py` has an uncommitted change.

## Test Command

```powershell
python -m pytest test_app.py test_location_write.py test_location_search.py test_location.py -v
```

## Results

- **Total tests:** 43
- **Passed:** 43
- **Failed:** 0
- **Warnings:** 97
- **Execution time:** Approximately 0.90 seconds

## Notes

- Updated `test_location.py` according to the approved D3 proposal.
- Added regression coverage for `find_nearest_volunteers_postgis()`.
- Retained distance calculation and address lookup tests.
- Combined test suite completed successfully.
- The latest `test_app.py` change is not yet committed.
