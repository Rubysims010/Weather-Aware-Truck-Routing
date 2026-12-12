# Weather-Aware Truck Routing (work in progress)

Backend (Django + DRF) in `backend/`. Frontend (React) coming next.

## Run the backend
```bash
cd backend
pip install -r requirements.txt
export MAPBOX_TOKEN=pk.your_token      # Windows PowerShell: $env:MAPBOX_TOKEN="pk...."
python manage.py runserver
python -m pytest
```

## Try it
POST http://127.0.0.1:8000/api/routes/
```json
{"origin": "Chicago, IL", "destination": "Denver, CO",
 "departure_time": "2026-12-11T06:00:00Z", "load_weight_lb": 42000}
```

## Assumptions (so far)
- Checkpoint spacing: 10 mi for trips < 150 mi, 25 mi for 150-500 mi, 50 mi beyond. Can be overridden with `interval_miles`.
- ETA at a checkpoint = departure time + driving time so far, from Mapbox per-segment durations (falls back to distance-proportional time).
- All times handled in UTC internally.
