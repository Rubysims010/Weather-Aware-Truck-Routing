import { useEffect, useMemo, useRef, useState } from 'react'
import '../mapSetup.js'
import Map, { Layer, Marker, NavigationControl, Popup, Source } from 'react-map-gl/maplibre'
import 'maplibre-gl/dist/maplibre-gl.css'
import { Box, Typography } from '@mui/material'
import {
  boundsOf,
  checkpointsToFeatureCollection,
  routesToFeatureCollection,
  routeToFeatureCollection,
} from '../lib/geo.js'
import { LEVEL_COLOR_EXPRESSION, LEVELS, ROUTE_COLORS, levelColor } from '../lib/risk.js'
import { formatMiles, formatTime } from '../lib/format.js'

const MAP_STYLE = import.meta.env.VITE_MAP_STYLE || 'https://tiles.openfreemap.org/styles/positron'

const ROUTE_COLOR_EXPRESSION = [
  'match', ['get', 'routeId'],
  ...ROUTE_COLORS.flatMap((c, i) => [i, c]),
  '#555555',
]

function Pin({ letter, color }) {
  return (
    <Box
      sx={{
        width: 28, height: 28, borderRadius: '50%', bgcolor: color, color: 'common.white',
        display: 'grid', placeItems: 'center', fontWeight: 700, fontSize: 14,
        border: '2px solid white', boxShadow: 2,
      }}
    >
      {letter}
    </Box>
  )
}

function Legend() {
  return (
    <Box
      sx={{
        position: 'absolute', left: 12, bottom: 28, bgcolor: 'rgba(255,255,255,0.92)',
        borderRadius: 2, boxShadow: 2, px: 1.5, py: 1,
      }}
    >
      <Typography variant="caption" sx={{ fontWeight: 700 }}>Checkpoint risk</Typography>
      {LEVELS.map((l) => (
        <Box key={l.name} sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
          <Box sx={{ width: 10, height: 10, borderRadius: '50%', bgcolor: l.color }} />
          <Typography variant="caption">{l.name}</Typography>
        </Box>
      ))}
    </Box>
  )
}

export default function RiskMap({ result, selectedId }) {
  const mapRef = useRef(null)
  const [popup, setPopup] = useState(null)
  const [hovering, setHovering] = useState(false)

  const routes = result?.routes ?? []
  const selected = routes.find((r) => r.id === selectedId)

  const allRoutes = useMemo(() => routesToFeatureCollection(routes), [result])
  const selectedRoute = useMemo(() => routeToFeatureCollection(selected), [result, selectedId])
  const checkpoints = useMemo(() => checkpointsToFeatureCollection(routes), [result])

  // Zoom to fit all routes whenever a new analysis arrives.
  useEffect(() => {
    setPopup(null)
    const bounds = boundsOf(routes)
    if (bounds && mapRef.current) {
      mapRef.current.fitBounds(bounds, { padding: 70, duration: 900 })
    }
  }, [result])

  function handleClick(e) {
    const f = e.features?.[0]
    if (!f) return setPopup(null)
    const [lng, lat] = f.geometry.coordinates
    setPopup({ lng, lat, p: f.properties })
  }

  return (
    <Box sx={{ position: 'absolute', inset: 0 }}>
      <Map
        ref={mapRef}
        initialViewState={{ longitude: -98, latitude: 39, zoom: 3.6 }}
        mapStyle={MAP_STYLE}
        style={{ width: '100%', height: '100%' }}
        interactiveLayerIds={['checkpoints']}
        onClick={handleClick}
        onMouseMove={(e) => setHovering(!!e.features?.length)}
        cursor={hovering ? 'pointer' : 'grab'}
      >
        <NavigationControl position="top-right" />

        {result && (
          <>
            {/* all three routes, thin and slightly faded */}
            <Source id="routes" type="geojson" data={allRoutes}>
              <Layer
                id="routes-base"
                type="line"
                layout={{ 'line-cap': 'round', 'line-join': 'round' }}
                paint={{ 'line-color': ROUTE_COLOR_EXPRESSION, 'line-width': 4, 'line-opacity': 0.45 }}
              />
            </Source>

            {/* the selected route drawn again on top: white casing + bold colour */}
            <Source id="selected" type="geojson" data={selectedRoute}>
              <Layer
                id="selected-casing"
                type="line"
                layout={{ 'line-cap': 'round', 'line-join': 'round' }}
                paint={{ 'line-color': '#ffffff', 'line-width': 10 }}
              />
              <Layer
                id="selected-line"
                type="line"
                layout={{ 'line-cap': 'round', 'line-join': 'round' }}
                paint={{ 'line-color': ROUTE_COLOR_EXPRESSION, 'line-width': 6 }}
              />
            </Source>

            {/* checkpoints of the selected route, coloured by risk */}
            <Source id="checkpoints" type="geojson" data={checkpoints}>
              <Layer
                id="checkpoints"
                type="circle"
                filter={['==', ['get', 'routeId'], selectedId ?? -1]}
                paint={{
                  'circle-color': LEVEL_COLOR_EXPRESSION,
                  'circle-radius': ['interpolate', ['linear'], ['zoom'], 3, 4, 8, 7, 12, 10],
                  'circle-stroke-color': '#ffffff',
                  'circle-stroke-width': 2,
                }}
              />
            </Source>

            <Marker longitude={result.origin[0]} latitude={result.origin[1]}>
              <Pin letter="A" color="#12355b" />
            </Marker>
            <Marker longitude={result.destination[0]} latitude={result.destination[1]}>
              <Pin letter="B" color="#12355b" />
            </Marker>

            {popup && (
              <Popup
                longitude={popup.lng}
                latitude={popup.lat}
                anchor="bottom"
                offset={14}
                closeOnClick={false}
                onClose={() => setPopup(null)}
              >
                <Box sx={{ minWidth: 190 }}>
                  <Typography variant="subtitle2" sx={{ color: levelColor(popup.p.level), fontWeight: 700 }}>
                    {popup.p.label} risk{popup.p.factor ? ` (${popup.p.factor})` : ''}
                  </Typography>
                  <Typography variant="caption" sx={{ display: 'block' }}>Mile {formatMiles(popup.p.mile).replace(' mi', '')}</Typography>
                  <Typography variant="caption" sx={{ display: 'block' }}>ETA {formatTime(popup.p.eta)}</Typography>
                  <Typography variant="caption" sx={{ display: 'block' }}>
                    Wind {Math.round(popup.p.wind)} mph (gusts {Math.round(popup.p.gust)})
                  </Typography>
                  <Typography variant="caption" sx={{ display: 'block' }}>Rain {Number(popup.p.rain).toFixed(2)} in/hr</Typography>
                  <Typography variant="caption" sx={{ display: 'block' }}>Snow {Number(popup.p.snow).toFixed(2)} in/hr</Typography>
                </Box>
              </Popup>
            )}
          </>
        )}
      </Map>
      {result && <Legend />}
    </Box>
  )
}
