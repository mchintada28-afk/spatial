# Nearby-volunteer matching improvements (SP-W2-009)

**Status:** design proposal for [Issue #64](https://github.com/saayam-for-all/spatial/issues/64). This note does not change production behavior.

**Code inspected on 2026-11-30:**

- Spatial [`origin/test` at `7374815`](https://github.com/saayam-for-all/spatial/commit/7374815d60cd0946cd15d462fdbf0e458d40ce58) (merge of pull request #70): [`app.py`](https://github.com/saayam-for-all/spatial/blob/7374815d60cd0946cd15d462fdbf0e458d40ce58/app.py), [`location.py`](https://github.com/saayam-for-all/spatial/blob/7374815d60cd0946cd15d462fdbf0e458d40ce58/location.py), [`config.py`](https://github.com/saayam-for-all/spatial/blob/7374815d60cd0946cd15d462fdbf0e458d40ce58/config.py), [`sql/find_nearest_volunteers.sql`](https://github.com/saayam-for-all/spatial/blob/7374815d60cd0946cd15d462fdbf0e458d40ce58/sql/find_nearest_volunteers.sql).
- Request `dev`, file content last changed in [`9019c2f`](https://github.com/saayam-for-all/request/commit/9019c2f308731ed1de52659967311602b891f1e9) (2026-09-22): [`VolunteerMatchServiceImpl.java`](https://github.com/saayam-for-all/request/blob/9019c2f308731ed1de52659967311602b891f1e9/src/main/java/org/sfa/request/service/impl/VolunteerMatchServiceImpl.java) and [`VolunteerMatchRepository.java`](https://github.com/saayam-for-all/request/blob/9019c2f308731ed1de52659967311602b891f1e9/src/main/java/org/sfa/request/repository/VolunteerMatchRepository.java).

No live database, `EXPLAIN` output, or deployment inventory was available. A route or class in the tree is not evidence that the service is deployed or serving traffic. Comments in code are labeled as comments. Nothing in the proposed sections is an approved team decision.

## 1. Purpose and scope

Issue #64 asks for a short design note on limitations of nearby-volunteer matching and for proposed next steps. In the code above, the services select volunteers separately. Spatial exposes `POST /findNearbyVolunteers`. Request’s `resolveMatchedVolunteerRecipients` builds the recipient list for its notification flow. This note did not re-read the dispatcher that calls that method.

This document records the current flows, the gaps that are visible in code, and a phased proposal. It does not add an endpoint, change a query, or decide which team owns matching.

Out of scope: implementing filters, changing the Request service, and removing the legacy tile lambda (`find_nearest_volunteers.py`). That file is still in the tree and uses a different table shape (`user_location`, `availability`). Whether it is deployed was not confirmed here.

## 2. Current architecture

### Spatial Flask / PostGIS flow

`app.find_nearest_volunteers` handles `POST /findNearbyVolunteers`.

1. The body must be a JSON object with `latitude` and `longitude`. `_is_number` accepts finite ints and floats and rejects booleans. Values must be in the WGS84 ranges (`app.py`).
2. `unit` must be `km` or `miles` (default `km`). `limit` must be an integer from 1 through `MAX_SEARCH_LIMIT` (50). The default is `DEFAULT_LIMIT` (10) in `config.py`.
3. Radius, in kilometers:
   - omitted: `DEFAULT_RADIUS_KM` (25)
   - `radius_km` present: that value, and it wins over `radius`
   - otherwise `radius`, divided by `MILES_PER_KM` (0.621371) when `unit` is `miles`
   - truthy `is_calamity`: `CALAMITY_RADIUS_KM` (200), and the supplied radius is ignored
   - the effective value must be greater than `MIN_SEARCH_RADIUS_KM` (0) and at most `MAX_SEARCH_RADIUS_KM` (1000)
4. `location.find_nearest_volunteers_postgis` multiplies kilometers by 1000 and binds `(longitude, latitude, longitude, latitude, meters, limit)`.
5. `sql/find_nearest_volunteers.sql` joins `{TABLE_USERS}`, `{TABLE_VOL_DETAILS}`, and `{TABLE_VOL_LOCATIONS}`. Those names come from `config.SCHEMA` (`DB_SCHEMA`, default `virginia_dev_saayam_rdbms`). `ST_DWithin` filters `volunteer_locations.curr_loc` against the caller’s point. `ST_Distance` orders the rows. `LIMIT` caps them.
6. The handler returns `200` with `{ "volunteers": [ { "user_id": "..." } ] }`. The SQL also selects latitude, longitude, and `distance_in_meters`; the Python loop keeps only `user_id`. Database failures return `500` and `SAAYAM-10502`.

Spatial does not build notification recipients.

### Request Java / Spring flow

`VolunteerMatchServiceImpl.resolveMatchedVolunteerRecipients` chooses a strategy from `requestTypeId`:

- `IN_PERSON`: `matchByProximity`, then `VolunteerMatchRepository.findVolunteersNearRequester`.
- Any other type, including a missing request type: `matchBySkill`, then `findVolunteersByCategory`.

In-person defaults are `saayam.matching.in-person.radius-meters` (25000) and `saayam.matching.in-person.max-volunteers` (25). The anchor is the requester’s `user_locations.curr_loc`. The Request code comment says `request.req_loc` is free text and has no coordinates. Candidates are `volunteer_locations` rows inside `ST_DWithin`, joined to `users` and `volunteer_details`. The requester is excluded (`u.user_id <> :requesterId`). Ordering is distance, then `user_id`.

Skill matching keeps users who have `user_skills.cat_id` for the request’s help category and a `volunteer_details` row, and it excludes the requester. That query has no `LIMIT`. A missing category returns an empty list and a warning log.

### Candidates, responses, and notifications

| | Spatial search | Request match |
| --- | --- | --- |
| Trigger | `POST /findNearbyVolunteers` | `resolveMatchedVolunteerRecipients` |
| Center | Body `latitude` / `longitude` | Requester row in `user_locations` |
| Candidates | `volunteer_locations` plus a `volunteer_details` row | Same candidate tables for in-person; `user_skills` for other types |
| Result | `user_id` list | `MatchedVolunteerRow` (`userId`, email, phone) |
| Notifications | None | `toRecipients`: one in-app recipient per match; an email recipient when `primary_email_address` is present |

The two matching classes above contain no call to Spatial. The repository comment says this query runs in-process because that code path has no HTTP client, and that `findVolunteersNearRequester` is the seam to replace if Spatial later owns these tables.

## 3. Verified limitations

**Radius units, defaults, and validation.** Spatial’s default search radius is 25 km. Request’s in-person default is 25,000 meters. Those are the same distance with different units. Spatial also accepts miles, a legacy `radius_km`, a caller `limit` up to 50, and a 200 km calamity override. Request’s proximity radius and cap are server configuration, not request-body fields. Spatial treats any truthy `is_calamity` as on, so the string `"false"` selects 200 km. `config.py` still comments that codes `SAAYAM-10009`–`10011` and `MAX_SEARCH_LIMIT` are proposed, while `find_nearest_volunteers` already sends those error strings.

**Proximity versus skills.** In-person selection in both services is distance plus “has a `volunteer_details` row.” Skills are used only on Request’s non-in-person path. The Request class comment says proximity alone does not show that a volunteer can do the job.

**Eligibility and availability.** Neither proximity query reads `users.user_status_id`. The repository comment says `user_status` has no committed seed, so there is no verified “active” value. The Spatial route text says “available volunteers,” but `find_nearest_volunteers.sql` has no availability predicate. The legacy lambda does filter `v.availability = TRUE`; that is a different query and is not the Flask contract.

**Requester exclusion and duplicates.** Request excludes the requester. Spatial’s SQL has no such predicate, so a volunteer searching near their own `volunteer_locations` point can be returned. Neither query uses `DISTINCT`. A user with more than one location row would appear more than once. Production uniqueness of `volunteer_locations.user_id` was not confirmed from DDL. Spatial orders only by distance, so equal distances have no stable tie-break. Request adds `user_id`.

**Schema coupling and ownership.** Request native SQL hardcodes `virginia_dev_saayam_rdbms`. Spatial’s read path substitutes `config.SCHEMA` with `str.format`. The insert path validates schema identifiers; this read path does not. The two services can therefore target different schemas, and they already use different anchor tables (`user_locations` versus a caller-supplied point).

**Missing location and zero matches.** Spatial returns `400` / `SAAYAM-10004` when latitude or longitude is absent. A query that matches nobody returns `200` and `"volunteers": []`. Request’s SQL requires a non-null `user_locations.curr_loc` for the requester. No such row produces an empty list. The method logs that empty result and does not throw. `toRecipients` then returns no recipients. The log text does not say whether the anchor was missing or nobody was in range.

**Performance and indexes.** Both proximity queries call `ST_DWithin`. PostGIS can use a GiST index for that predicate on a `geography` column. Spatial casts `curr_loc` and the search point with `::geography` inside `sql/find_nearest_volunteers.sql`. Request does not cast: `ST_DWithin(vl.curr_loc, rl.curr_loc, :radiusMeters)`. The Request comment says `volunteer_locations.curr_loc` is `geography(Point, 4326)` with a GiST index. That catalog entry was not checked, and neither was the type of `user_locations.curr_loc`. If either Request column is `geometry`, PostGIS treats the radius as degrees. No `EXPLAIN` output was captured. The skill query has no `LIMIT`, so the statement itself does not cap the number of matches. That is not a measured row count.

## 4. Proposed improvements

These phases are a suggested order for review. They are not an approved plan.

**Phase 1 — one matching contract.** Document one radius unit at the boundary (kilometers in the API, meters in PostGIS), one default (25 km unless the teams pick another), and one cap. Accept `is_calamity` only as a JSON boolean. Exclude the requester or an explicit `exclude_user_id`. Define a stable order: distance, then `user_id`. State that a `volunteer_details` row is the only eligibility rule until status data exists. Keep returning an empty list for zero matches, and define one error for a missing search anchor.

**Phase 2 — ownership.** Prefer Spatial as the owner of the proximity SQL, with Request calling that contract when it needs candidates. Until that client exists, keep `findVolunteersNearRequester` as the only Request seam, and stop describing it as a mirror of `sql/find_nearest_volunteers.sql`. Request remains the owner of notification policy (`IN_APP`, `EMAIL`). Do not move email or phone into the Spatial response as part of search.

**Phase 3 — skill plus proximity, then ranking.** For in-person requests, add an optional help-category constraint after the teams agree it is required. Rank by distance first. Add further ranking only with an approved rule. Do not invent a score from columns that are not in the current queries.

**Phase 4 — observability and rollout.** Log strategy, radius in meters, candidate count, and empty-match reason (no anchor versus none in range) without logging contact details. Compare Spatial and Request candidate ids in a shadow read before switching Request off its own SQL. Roll out behind the existing Request properties (`radius-meters`, `max-volunteers`) so the current defaults stay in place until changed on purpose.

## 5. API / contract proposal

**PROPOSED. This is not an existing endpoint and is not implemented.**

Search returns candidates. Notification recipients stay inside Request.

Proposed search fields. These are not accepted by the current route:

| Field | Type and unit | Rule |
| --- | --- | --- |
| `latitude`, `longitude` | numbers, WGS84 degrees | Required for a coordinate search. Same ranges as today. |
| `radius` | number | Required to be explicit in new clients. Unit comes from `unit`. |
| `unit` | `km` or `miles` | Default `km`. Convert miles with the current factor, then pass meters to PostGIS. |
| `limit` | integer | `1`–`50` unless the cap is changed by decision. |
| `exclude_user_id` | string | Omit this user. Request would send the requester id. |
| `help_category_id` | string, optional | Phase 3. Ignored until skill-and-proximity is approved. |
| `is_calamity` | boolean, optional | `true` selects the approved calamity radius. Other JSON types are rejected. |

Illustrative call. This example includes proposed parameters and is not a request the current `POST /findNearbyVolunteers` endpoint supports. `exclude_user_id` and `help_category_id` are not accepted today.

```http
POST /findNearbyVolunteers
Content-Type: application/json

{
  "latitude": 37.7749,
  "longitude": -122.4194,
  "radius": 10,
  "unit": "km",
  "limit": 5,
  "exclude_user_id": "requester-example",
  "help_category_id": "EXAMPLE-CATEGORY"
}
```

Illustrative success body. The ids and distances are placeholders, not measured results. `distance_m` is proposed so callers can show order. Today the SQL computes `distance_in_meters` and the Python loop discards it.

```json
{
  "volunteers": [
    { "user_id": "vol-9", "distance_m": 840.2 },
    { "user_id": "vol-4", "distance_m": 2104.0 }
  ]
}
```

Request would map each candidate to its own recipient list: always `IN_APP`, plus `EMAIL` when the address is already loaded in Request. Phone remains unused until a channel is specified. A missing requester location stays a Request outcome (no proximity candidates), not a Spatial coordinate error.

## 6. Testing and validation

Add these as tests when a phase is approved. Do not treat the current `test_app.py` radius cases as proof of the converted value: they assert HTTP 200 only.

- Unit conversion: 10 miles becomes `10 / 0.621371` km, then meters. `radius_km` stays in kilometers. Boundary: just above 0 km, 1000 km, and values outside that range.
- Current behavior: JSON boolean `true` selects the 200 km calamity radius, and JSON boolean `false` does not. The JSON string `"false"` is truthy, so the current route selects the calamity radius. Proposed stricter validation rejects that string as invalid instead of treating it as boolean `false`.
- A missing or null requester `user_locations.curr_loc` makes `findVolunteersNearRequester` return no rows, so `toRecipients` returns no recipients. This note did not re-read the dispatcher. Missing Spatial coordinates stay `400`.
- The excluded user is absent even when their point is inside the radius.
- Skill and eligibility: with no approved status value, tests should lock the current rule (a `volunteer_details` row) and fail if a status predicate appears without a seeded value. Phase 3 tests should require the category only after that filter is accepted.
- Ordering is distance then `user_id`. Two rows for one user are either collapsed or asserted as duplicates, once DDL uniqueness is known. `limit` cuts the ordered list.
- Performance: run `EXPLAIN (ANALYZE, BUFFERS)` on the Spatial SQL and on `findVolunteersNearRequester` against a realistic copy. Record whether `ST_DWithin` uses a GiST index. Do not publish timings that were not measured.

## 7. Open decisions and dependencies

1. **Who owns proximity selection?** Spatial’s HTTP query, or Request’s native SQL, until a client exists.
2. **Who owns eligibility and notification policy?** The code today splits “has `volunteer_details`” (both) from recipient channels (Request only).
3. **What is an active or available volunteer?** `user_status` has no committed seed, according to the Request repository comment. `availability` appears in the legacy lambda, not in the Flask SQL.
4. **Which radius and ranking rules are approved?** Defaults differ in shape (body radius and calamity versus fixed 25 km and cap 25). No ranking beyond distance is implemented.
5. **Dependency:** confirm `user_locations.curr_loc` and `volunteer_locations.curr_loc` types, and whether a GiST index exists, before relying on meter radii.
6. **Dependency:** Issue #57 / deployment facts still decide whether `find_nearest_volunteers.py` is a live contract. This note does not.

## 8. Next steps

1. Review this note on a pull request into `test`. Resolve the four decisions in section 7 before any code change.
2. Run the `EXPLAIN (ANALYZE, BUFFERS)` checks and record the column types. Attach the plans to the pull request or a follow-up; do not guess index use.
3. After approval, change only the agreed contract: boolean calamity, requester exclusion, stable ordering, and one sentence in the Request repository comment that the SQL is not the same as Spatial’s.
4. Add the tests in section 6 for that slice. Leave skill-and-proximity, distance in the response, and the Request HTTP client for later phases.
5. Shadow-compare candidate ids, then switch notification input only when the counts match for the agreed radius and cap.
