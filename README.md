# Spatial

Saayam's **Spatial** microservice stores volunteer locations in PostgreSQL + PostGIS and finds nearby volunteers for in-person help requests.

## Architecture & Deployment

- **Entry point (AWS Lambda):** `geoSpatialAPI` (`us-east-1`, Python 3.13, `lambda_function.lambda_handler` → `app.py` via `serverless_wsgi`)
- **API Gateway:** `spatial-api` (`vzoydlfqvj`, stage `dev`), stripping `/v1/spatial` and `/dev/spatial/v0.0.1`
- **Database:** PostgreSQL + PostGIS (`<DB_SCHEMA>.volunteer_locations`)

For full AWS, branch, and contract details, see:
- [`API.md`](./API.md) — HTTP endpoints and examples
- [`docs/INTEGRATION_CONTRACTS.md`](./docs/INTEGRATION_CONTRACTS.md) — Request/response & DB contracts
- [`docs/DEPLOYMENT_FACTS.md`](./docs/DEPLOYMENT_FACTS.md) — Verified AWS Lambda, API Gateway, and IAM/SSM facts
- [`docs/BRANCHES.md`](./docs/BRANCHES.md) — Branching policy (PRs target `test`)

## Project Structure

- `app.py` — Flask routes (`/updateVolunteerLocation`, `/findNearbyVolunteers`, `/getVolunteerLocation`)
- `lambda_function.py` — AWS Lambda handler bridging API Gateway to Flask
- `location.py` — Geocoding (Nominatim), DB connection, and PostGIS queries
- `sql_query.py` — Parameterized SQL builders and schema identifier validation
- `get_volunteer_location.py` — Latest volunteer location lookup
- `config.py` — Environment-based DB config and validation constants

## Local Setup & Tests

1. Create and activate a virtual environment:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt -r requirements-dev.txt
   ```
3. Configure `.env` from `.env.example` and run the test suite:
   ```bash
   pytest
   ```
4. Run the Flask app locally:
   ```bash
   python app.py
   ```
