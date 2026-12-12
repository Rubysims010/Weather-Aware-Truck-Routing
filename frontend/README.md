# Weather-Aware Truck Routing: frontend

React + Vite + Material UI + MapLibre GL (through react-map-gl).

## Run it
```bash
npm install
cp .env.example .env        # Windows PowerShell: copy .env.example .env
npm run dev                 # opens http://localhost:5173
```
The Django backend must be running too (default http://127.0.0.1:8000, change it with VITE_API_URL in `.env`).

## Check it
```bash
npm test         # unit tests + a full App flow test (the map is replaced by a stand-in)
npm run build    # production build into dist/
```

## Layout
- `src/App.jsx`: page layout and the state (result, selected route, loading, error)
- `src/components/TripForm.jsx`: the input form and its validation
- `src/components/RouteCards.jsx`: one card per route, with the risk breakdown bar
- `src/components/RiskMap.jsx`: map, route lines, risk-coloured checkpoints, popup
- `src/api.js`: the only file that talks to Django
- `src/lib/`: risk colours, formatting, GeoJSON helpers (plain functions, unit tested)
