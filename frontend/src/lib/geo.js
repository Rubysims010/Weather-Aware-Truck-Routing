// Turning the API response into the shapes the map wants (GeoJSON).

export function routesToFeatureCollection(routes) {
  return {
    type: 'FeatureCollection',
    features: routes.map((r) => ({
      type: 'Feature',
      properties: { routeId: r.id },
      geometry: { type: 'LineString', coordinates: r.geometry },
    })),
  }
}

export function routeToFeatureCollection(route) {
  return route ? routesToFeatureCollection([route]) : { type: 'FeatureCollection', features: [] }
}

// Every checkpoint of every route as a point. Properties must be flat (map engines flatten nested ones).
export function checkpointsToFeatureCollection(routes) {
  const features = []
  for (const r of routes) {
    for (const cp of r.checkpoints) {
      features.push({
        type: 'Feature',
        properties: {
          routeId: r.id,
          level: cp.risk.level,
          label: cp.risk.label,
          factor: cp.risk.main_factor ?? '',
          mile: cp.mile,
          eta: cp.eta,
          wind: cp.weather.wind_mph,
          gust: cp.weather.gust_mph,
          rain: cp.weather.rain_in_hr,
          snow: cp.weather.snow_in_hr,
        },
        geometry: { type: 'Point', coordinates: [cp.lon, cp.lat] },
      })
    }
  }
  return { type: 'FeatureCollection', features }
}

// [[minLon, minLat], [maxLon, maxLat]] around every route, or null if there are none.
export function boundsOf(routes) {
  let minLon = Infinity, minLat = Infinity, maxLon = -Infinity, maxLat = -Infinity
  for (const r of routes) {
    for (const [lon, lat] of r.geometry) {
      if (lon < minLon) minLon = lon
      if (lon > maxLon) maxLon = lon
      if (lat < minLat) minLat = lat
      if (lat > maxLat) maxLat = lat
    }
  }
  return Number.isFinite(minLon) ? [[minLon, minLat], [maxLon, maxLat]] : null
}
