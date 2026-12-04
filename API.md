# Spatial API Reference

Base URL (API Gateway `dev` stage): `https://vzoydlfqvj.execute-api.us-east-1.amazonaws.com/dev`  
Custom domain prefix: `/v1/spatial`

> **Auth:** `POST /updateVolunteerLocation` and `POST /findNearbyVolunteers` require a `COGNITO_USER_POOLS` token (`Authorization: Bearer <token>`).

---

## 1. `POST /updateVolunteerLocation`

Stores or updates a volunteer's location using GPS coordinates (preferred) or an address fallback.

```bash
curl -X POST https://vzoydlfqvj.execute-api.us-east-1.amazonaws.com/dev/updateVolunteerLocation \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <COGNITO_TOKEN>" \
  -d '{
    "user_id": "volunteer-123",
    "latitude": 37.3382,
    "longitude": -121.8863
  }'
```

- **200 OK:** `{"message": "Location updated successfully", "data": { ... }}`
- **400 Bad Request:** `{"error": "<validation message>"}`
- **500 Internal Server Error:** `{"error": "<process failed>"}`

---

## 2. `POST /findNearbyVolunteers`

Finds nearest available volunteers within a radius (supports `km`, `miles`, or `is_calamity`).

```bash
curl -X POST https://vzoydlfqvj.execute-api.us-east-1.amazonaws.com/dev/findNearbyVolunteers \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <COGNITO_TOKEN>" \
  -d '{
    "latitude": 37.3382,
    "longitude": -121.8863,
    "radius": 10,
    "unit": "km",
    "limit": 20,
    "is_calamity": false
  }'
```

- **200 OK:** `{"volunteers": [ ... ]}`
- **400 Bad Request:** `{"error": "<validation message>"}`
- **500 Internal Server Error:** `{"error": "<find failed>"}`

---

## 3. `GET /getVolunteerLocation`

Returns the latest stored location for a `user_id`.

```bash
curl "https://vzoydlfqvj.execute-api.us-east-1.amazonaws.com/dev/getVolunteerLocation?user_id=volunteer-123"
```

- **200 OK:** `{ ... }`
- **400 Bad Request:** `{"error": "<user_id required>"}`
- **404 Not Found:** `{"error": "<location not found>"}`
- **500 Internal Server Error:** `{"error": "<get failed>"}`
