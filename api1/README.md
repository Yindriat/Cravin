# API 1 - Restaurant Location Service

## Overview
API 1 manages restaurant location data and provides search endpoints by:
- city
- cuisine
- nearby coordinates
- bounding box (for full-area queries like Paris)

This service is isolated to Database 1 only.

## Project Structure

```text
api1/
├── src/
│   ├── main.py
│   └── requirements.txt
├── Dockerfile
├── .dockerignore
└── .env.example
```

## Requirements Coverage

- Database isolation: API 1 uses only DB1 environment variables
- Pinned image: `python:3.11-slim`
- Security: non-root user in Dockerfile
- Health check: `/health` endpoint + Docker healthcheck
- Persistence: named volume `api1-db-data`

## Environment Setup

Copy env file:

```bash
cp api1/.env.example api1/.env
```

Set DB values in `api1/.env`.

## Run API 1

From repo root:

```bash
cd /Users/manthrikishankumar/team_01
docker-compose up -d --build
docker-compose ps
```

Stop:

```bash
docker-compose down
```

## Health Check

```bash
curl -s http://localhost:8000/health | python3 -m json.tool
```

## Core API Usage

Get all:

```bash
curl -s "http://localhost:8000/api/restaurants?limit=50&offset=0" | python3 -m json.tool
```

Get by id:

```bash
curl -s http://localhost:8000/api/restaurants/1 | python3 -m json.tool
```

Filter by cuisine:

```bash
curl -s "http://localhost:8000/api/restaurants?cuisine=french&limit=100" | python3 -m json.tool
```

Filter by city:

```bash
curl -s "http://localhost:8000/api/restaurants?city=paris&limit=100" | python3 -m json.tool
```

Filter by city + cuisine:

```bash
curl -s "http://localhost:8000/api/restaurants?city=paris&cuisine=french&limit=100" | python3 -m json.tool
```

Nearby search:

```bash
curl -s "http://localhost:8000/api/restaurants/search/nearby?latitude=48.8566&longitude=2.3522&radius=5000" | python3 -m json.tool
```

Stats:

```bash
curl -s http://localhost:8000/api/stats | python3 -m json.tool
```

## Load Paris Restaurants from OSM

Use OSM sync endpoint:

```bash
curl -s -X POST http://localhost:8000/api/restaurants/osm/sync \
  -H "Content-Type: application/json" \
  -d '{"latitude":48.8566,"longitude":2.3522,"radius":1}' | python3 -m json.tool
```

Repeat with nearby centers to collect more records.

## Access All Paris Data (Recommended)

Use bounding box filter to fetch all rows within Paris area:

```bash
curl -s "http://localhost:8000/api/restaurants?min_lat=48.8156&max_lat=48.9022&min_lon=2.2241&max_lon=2.4699&limit=10000" | python3 -m json.tool
```

Paris + cuisine:

```bash
curl -s "http://localhost:8000/api/restaurants?min_lat=48.8156&max_lat=48.9022&min_lon=2.2241&max_lon=2.4699&cuisine=french&limit=10000" | python3 -m json.tool
```

## API Endpoints

- `GET /health`
- `GET /api/restaurants`
- `GET /api/restaurants/<id>`
- `GET /api/restaurants/search/nearby`
- `POST /api/restaurants`
- `POST /api/restaurants/osm/sync`
- `GET /api/stats`

## Query Parameters (`GET /api/restaurants`)

- `limit` (default 50)
- `offset` (default 0)
- `cuisine`
- `city`
- `min_lat`
- `max_lat`
- `min_lon`
- `max_lon`

## Current Database Schema

Table: `restaurants`

- `id` SERIAL PRIMARY KEY
- `osm_id` BIGINT UNIQUE
- `name` VARCHAR(255)
- `cuisine` VARCHAR(255)
- `latitude` DECIMAL(9,6)
- `longitude` DECIMAL(9,6)
- `address` TEXT
- `opening_hours` TEXT
- `phone` VARCHAR(20)
- `website` VARCHAR(255)
- `rating` DECIMAL(2,1)
- `created_at` TIMESTAMP
- `updated_at` TIMESTAMP

Indexes include coordinate index for latitude/longitude filtering.

## Notes

- If you hit `/`, you will get `{"error":"Endpoint not found"}`. Use valid endpoints above.
- Use `curl`, not `url`.
- API 1 should not connect to any database other than Database 1.
