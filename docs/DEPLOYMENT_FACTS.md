# Spatial — Deployment Facts

**Task:** SP-W1-002 (P0)  
**Owner:** Team Lead (@Tanmay-Godse) — covering Engineer 4 until assigned  
**Last updated:** 2026-12-08

**Tracking:** [#47](https://github.com/saayam-for-all/spatial/issues/47), [#57](https://github.com/saayam-for-all/spatial/issues/57)

Status labels used below:

| Label | Meaning |
| --- | --- |
| **Verified** | Confirmed from repository source, Git history, the AWS inventory in this document, or a recorded team-lead decision |
| **Unknown** | Needs AWS console / DevSecOps / frontend confirmation |
| **Decision** | Organization process rule recorded on #47 (2026-11-10) |

---

## 1. Branch and merge policy

| Fact | Status | Source |
| --- | --- | --- |
| Default working branch is **`test`** | **Decision** | [#47](https://github.com/saayam-for-all/spatial/issues/47) (2026-11-10) |
| Team Lead merges into **`dev`** and **`main`** | **Decision** | [#47](https://github.com/saayam-for-all/spatial/issues/47) (2026-11-10) |
| Engineers open pull requests against **`test`** | **Decision** | Follows default-branch rule |
| `main` currently contains primarily README and LICENSE | **Verified** | Git history on `main` |
| Sprint security and reliability fixes are on `dev` (#43–#45, #48); SP-W1-006 was also applied on `test` (#50) | **Verified** | GitHub pull requests |

See also: [`docs/BRANCHES.md`](./BRANCHES.md).

---

## 2. Lambda handlers in this repository

Inventory of every `lambda_handler` defined in the repository:

| # | File | Handler string (typical) | Purpose | Likely status |
| --- | --- | --- | --- | --- |
| A | [`lambda_function.py`](../lambda_function.py) | `lambda_function.lambda_handler` | Bridges API Gateway to Flask (`serverless_wsgi`). Strips `/v1/spatial` and `/dev/spatial/v0.0.1`, then routes to `app.py`. | **Verified** active handler of `geoSpatialAPI` |
| B | [`find_nearest_volunteers.py`](../find_nearest_volunteers.py) | `find_nearest_volunteers.lambda_handler` | Standalone POST nearby-volunteer search using tile-based lookup and older `user_location` / `users` tables | **Not an active handler** in the completed `us-east-1` inventory. File retained |
| C | [`get_user_location.py`](../get_user_location.py) | `get_user_location.lambda_handler` | Standalone GET location by `user_id` path parameter; older schema | **Not an active handler** in the completed `us-east-1` inventory. File retained |
| D | [`put_user_location.py`](../put_user_location.py) | `put_user_location.lambda_handler` | Standalone POST location update (IP / address); older schema | **Not an active handler** in the completed `us-east-1` inventory. File retained |

Flask routes served when handler A is configured ([`app.py`](../app.py)):

| Method | Path (after prefix strip) | Purpose |
| --- | --- | --- |
| POST | `/updateVolunteerLocation` | Save volunteer location (GPS or address) |
| POST | `/findNearbyVolunteers` | Nearby search via PostGIS helper |
| GET | `/getVolunteerLocation` | Latest location for a `user_id` |

### Historical deployment clue (not live proof)

| Fact | Status | Source |
| --- | --- | --- |
| Branch `lambda-ci-test-sudarshan` referenced Lambda **`saayam-geo-spatial-lambda`** (`us-east-1`), Python 3.9, handler **`find_nearest_volunteers.lambda_handler`** | **Verified** (Git history only) | Branch audit / [#47](https://github.com/saayam-for-all/spatial/issues/47) |
| Whether that function still exists or still uses that handler | **Verified** | `saayam-geo-spatial-lambda` was not found in the `us-east-1` inventory below |

### AWS Lambda inventory (`us-east-1`, Verified 2026-12-04)

| Function name | Runtime / Arch | Handler | Triggers | Last modified | Status |
| --- | --- | --- | --- | --- | --- |
| **`geoSpatialAPI`** | Python 3.13 / x86_64 | `lambda_function.lambda_handler` | 8 API Gateway triggers (`spatial-api` + stale) | ~8 months ago | **Active** (live `v1/spatial` target; `psycopg2` layer v2; note: deployed `lambda_function.py` strips `/dev` & `/v1/spatial` and adds CORS headers, whereas repo strips `/dev/spatial/v0.0.1` & `/v1/spatial` without CORS) |
| `updatedgeospatialapi` | Python 3.14 / arm64 | `lambda_function.lambda_handler` | None | ~10 months ago | **Inactive / Stale** (candidate for deletion) |
| `spatial-dev` | Python 3.11 / x86_64 | `handler.lambda_handler` (Zappa) | None | ~2 years ago | **Inactive / Stale** (candidate for deletion) |
| `saayam-geo-spatial-lambda` | — | — | — | — | **Not found** in `us-east-1` |

### Remaining follow-up

The `us-east-1` inventory is complete for this task. Team lead confirmation recorded for [#57](https://github.com/saayam-for-all/spatial/issues/57):

1. `geoSpatialAPI` is the only active Lambda identified. Its handler is `lambda_function.lambda_handler`.
2. `spatial-dev` and `updatedgeospatialapi` have no triggers. AWS deletion of those functions still needs admin approval.
3. Handlers B, C, and D do not appear on any function in that inventory. The three Python files stay in the repository until explicit deletion approval. Source inspection of webapp and mobileapp is in section 9. That inspection does not by itself prove that no other caller exists.

---

## 3. API Gateway and Cognito

| Fact | Status | Source |
| --- | --- | --- |
| Clients call `v1/spatial/...` (webapp and mobileapp endpoint maps) | **Verified** | Client `endpoints.json` (see SP-W1-011) |
| Cognito authentication and authorization are owned by the **frontend** team | **Decision** | [#47](https://github.com/saayam-for-all/spatial/issues/47) (2026-11-10) |
| Whether the Spatial API Gateway stage still requires a Cognito authorizer on the Spatial side | **Verified** | `spatial-api` (`vzoydlfqvj`, stage `dev`) has `COGNITO_USER_POOLS` on `POST /updateVolunteerLocation` and `POST /findNearbyVolunteers`; `ANY /{proxy+}` has `NONE` |
| Authorizer type / name on `v1/spatial` today | **Verified** | `COGNITO_USER_POOLS` on `POST /updateVolunteerLocation` and `POST /findNearbyVolunteers` (`vzoydlfqvj`, stage `dev`); `NONE` on `ANY /{proxy+}` |

---

## 4. Credentials, Parameter Store, and secrets

| Fact | Status | Source |
| --- | --- | --- |
| Database configuration print statements removed from `test` / `dev` | **Verified** | [PR #43](https://github.com/saayam-for-all/spatial/pull/43) |
| Rotate the database password because of those prints | **Not required** (database refreshed) | [#46](https://github.com/saayam-for-all/spatial/issues/46) (closed) |
| Branch `AWSintegration` includes an SSM helper; example parameter path `/dev/saayam/db/Virginia/Spatial/user` | **Verified** (code on branch) | [`AWSintegration`](https://github.com/saayam-for-all/spatial/tree/AWSintegration) |
| Whether SSM is live for the **currently deployed** Lambda | **Unknown** (blocked on IAM) | `TanmayG` lacks `ssm:DescribeParameters`; `geoSpatialAPI` does not use SSM yet |
| Lambda IAM permissions for `ssm:GetParameter` / `kms:Decrypt` | **Verified (Missing)** | `geoSpatialAPI-role-2xvfn4j0` only has `AWSLambdaBasicExecutionRole` (CloudWatch Logs); needs `ssm:GetParameter` + `kms:Decrypt` for SP-W1-013 |

---

## 5. CloudWatch

| Fact | Status | Source |
| --- | --- | --- |
| CloudWatch access can be granted once an active Lambda is identified | **Decision** | [#47](https://github.com/saayam-for-all/spatial/issues/47) (2026-11-10) |
| Team Lead will request access by naming specific function(s) after inventory | **Ready** | Active function identified: **`geoSpatialAPI`** (`us-east-1`) |

---

## 6. Open checklist (Team Lead / DevSecOps)

Use during the AWS review; mark items **Verified** when complete.

- [x] List all Lambdas whose name or tags suggest Spatial / geo / location
- [x] For each: **function name**, **runtime**, **handler**, **last modified**, **last invoke** (if available)
- [x] Match handler string to row A–D above (or “other”)
- [x] Confirm API Gateway routes for `v1/spatial` → which Lambda (`geoSpatialAPI` via `spatial-api` `vzoydlfqvj`)
- [x] Match handlers B–D to the completed inventory: none is an active handler
- [x] Inspect `saayam-for-all/webapp` and `saayam-for-all/mobileapp` on `test` and `dev` (section 9)
- [ ] Frontend lead confirmation that no other branch or client calls `findNearbyVolunteers`, `getVolunteerLocation`, or handlers B–D
- [ ] For each **active** function: draft wiki page; request CloudWatch for the Team Lead (`geoSpatialAPI`)
- [ ] For each **inactive** function: propose deletion (admin approval: `spatial-dev`, `updatedgeospatialapi`)
- [ ] Only then resume SP-W1-013 (SSM) against the live function (needs `ssm:GetParameter` + `kms:Decrypt` on `geoSpatialAPI-role-2xvfn4j0`)

---

## 7. Related sprint work

| ID | Impact of this document |
| --- | --- |
| SP-W1-013 | Live handler is `geoSpatialAPI`. SSM remains blocked on `ssm:GetParameter` and `kms:Decrypt` |
| SP-W1-009 | Prefer “frontend owns Cognito”; add Spatial-side checks only if API Gateway still requires them or product asks |
| SP-W1-011 | Client paths assume `v1/spatial` and a Cognito token attached by the frontend |
| SP-W2-007 | Wiki pages for active Lambdas and the three Git branches |
| SP-W1-008 | Legacy handler audit and retention decision (section 9). Repository deletion of B–D is on hold |

---

## 8. Change log

| Date | Change |
| --- | --- |
| 2026-11-10 | Initial document: repository handler inventory, admin decisions from [#47](https://github.com/saayam-for-all/spatial/issues/47), [#46](https://github.com/saayam-for-all/spatial/issues/46) closed; Team Lead owns E4 / SP-W1-002 |
| 2026-11-10 | Editorial pass: professional wording for repository documentation |
| 2026-12-08 | SP-W1-008: handler A is the verified `geoSpatialAPI` handler. Handlers B–D are not active handlers in the completed inventory. Webapp and mobileapp `test`/`dev` findings and the retention decision are in section 9 |

---

## 9. Legacy dependency audit (SP-W1-008)

Audited on 2026-12-08 against `origin/test` `f1b2d66`. The three files were not modified. **Decision: retain all three until explicit deletion approval.** They are not active Lambda handlers in the completed `us-east-1` inventory. That is not a finding that the files are completely unused.

None of the three modules is imported by `app.py`, the test suite, `.github/workflows/ci.yml`, or a packaging file. CI imports `app` only. Documentation references in this file and in `docs/MATCHING_IMPROVEMENTS.md` are documentation, not runtime calls. The historical `lambda-ci-test-sudarshan` branch named `find_nearest_volunteers.lambda_handler` for `saayam-geo-spatial-lambda`; that function was not found in `us-east-1`.

On the current tree, `get_user_location` imports. `find_nearest_volunteers` and `put_user_location` do not: `util.py` no longer defines `lat_lon_to_tile_id`, `get_neighboring_tiles`, `get_location_by_ip`, or `get_location_by_address`. An older deployed package could still contain those helpers. This repository has no Serverless or Docker file that packages the standalone handlers.

| Legacy file | Current replacement | Internal dependencies | Deployment evidence | Frontend verification | Recommended action |
| --- | --- | --- | --- | --- | --- |
| `find_nearest_volunteers.py` | `POST /findNearbyVolunteers` in `app.py`, through `location.find_nearest_volunteers_postgis` and `sql/find_nearest_volunteers.sql` | Not imported by application code or tests. Import fails on current `util.py`. DB: unqualified `users`, `user_location`, `volunteer_details`. Env: `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD` (required, no defaults) | Handler string is not on `geoSpatialAPI`, `updatedgeospatialapi`, or `spatial-dev`. Historical function name was not found | No call in the inspected frontend trees | Retain |
| `get_user_location.py` | `GET /getVolunteerLocation` in `app.py`, through `get_volunteer_location.get_latest_location_from_db` | Not imported by application code or tests. The module imports on the current tree. DB: `users` joined to `user_location`, path parameter `user_id`. Same five required DB env vars | Handler string is not on any inventoried function | No call in the inspected frontend trees | Retain |
| `put_user_location.py` | `POST /updateVolunteerLocation` in `app.py`, through `location.process_location_data` | Not imported by application code or tests. Import fails on current `util.py`. DB writes: `user_location`, `users`, `volunteer_details`, using source IP or address. Same five required DB env vars | Handler string is not on any inventoried function | Clients call the Flask route over HTTP, not this handler | Retain |

The replacements are the current product routes. They are not drop-in copies. Search and read use `DB_SCHEMA` (default `virginia_dev_saayam_rdbms`) and `volunteer_locations`. The update route stores GPS or a Nominatim address. It does not geocode from the caller IP or write `users` and `volunteer_details`.

### Frontend source checked

No AWS calls were made. These clones were read only.

| Repository | Branch | Commit | What the source does |
| --- | --- | --- | --- |
| `saayam-for-all/webapp` | `test` | `cd4b786a042a8dc059d7f86edea69165cbf5767c` | `src/services/endpoints.json:49` maps `UPDATE_VOLUNTEER_LOCATION` to `v1/spatial/updateVolunteerLocation`. `src/services/volunteerLocationTracker.js:180` posts that path with Axios. Callers send GPS at lines 210–214 or `address` at line 234. `src/routes/ProtectedRoute.jsx:44` starts tracking. |
| `saayam-for-all/webapp` | `dev` | `33236cd395ecf59fe4202e2eba440e17e4b1ea40` | Same path at `src/services/endpoints.json:46` and `src/services/volunteerLocationTracker.js:180`. `src/routes/ProtectedRoute.jsx:46` starts tracking. |
| `saayam-for-all/webapp` | `main` | `27e376374ea7ba5a8c7c6dfe879dbdabf9376ef5` | `src/services/endpoints.json` has no `v1/spatial` entry. |
| `saayam-for-all/mobileapp` | `test` | `237c312098536509c60a43a37391788b89e7d45b` | `services/endpoints.json:39` and `services/volunteerLocationTracker.js:155` post the same update path (GPS at line 185, address at line 209). No other file imports the tracker. |
| `saayam-for-all/mobileapp` | `dev` | `e81d0a62900b3a89d498d11f57dca42fc93c2958` | Same update path at `services/endpoints.json:37` and `services/volunteerLocationTracker.js:155`. No other file starts the tracker. `package-lock.json` contains the transitive package `@aws/lambda-invoke-store`; application source does not invoke Lambda. |
| `saayam-for-all/mobileapp` | `main` | `106dc10d0b895309de4a86b23393eb2c34a569c1` | Tree is `LICENSE`, `README.md`, and `.github/workflows/blank.yml`. |

`findNearbyVolunteers`, `getVolunteerLocation`, and the three handler module names do not appear in the `test` or `dev` trees above. Both clients post through Axios (`webapp/src/services/api.js:6`, `mobileapp/services/api.js:5`) and attach a Cognito ID token. They do not name `geoSpatialAPI`.

**Question for the frontend lead:** On webapp and mobileapp `test` and `dev`, the only Spatial path in source is `POST /v1/spatial/updateVolunteerLocation`. Are any other branches, apps, or jobs still calling `POST /v1/spatial/findNearbyVolunteers`, `GET /v1/spatial/getVolunteerLocation`, or the standalone handlers `find_nearest_volunteers`, `get_user_location`, and `put_user_location`?
