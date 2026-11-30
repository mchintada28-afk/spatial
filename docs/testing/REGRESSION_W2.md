# Week 2 Regression Test Report

## Regression Run

- **Branch:** `sp-w2-005-regression-tests`
- **Base commit:** `a1c50edd231db34ab99acb68aa53b076353b1e15b`
- **Python:** 3.12.10
- **Date:** November 30, 2026

## Test Command

```powershell
python -m pytest test_app.py test_location_write.py test_location.py -v
```

## Results

- **Total tests:** 40
- **Passed:** 40
- **Failed:** 0
- **Warnings:** 97
- **Execution time:** Approximately 0.50 seconds

## Notes

- Updated `test_location.py` to align regression coverage with the current location module.
- Added tests for `find_nearest_volunteers_postgis`, covering successful results, empty results, and database connection cleanup on errors.
- Retained and updated address lookup and distance calculation tests.
- Removed obsolete tests for deprecated tiling and IP-based location functionality.
- Added GET `/getVolunteerLocation` endpoint tests covering successful retrieval and error responses (200, 400, 404, and 500).
- All 40 tests passed in the combined regression run.
- 97 warnings were reported; no test failures occurred.
- This regression run was performed on the working tree before the final commit.
