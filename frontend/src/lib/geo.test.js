import { describe, expect, it } from 'vitest'
import { boundsOf, checkpointsToFeatureCollection, routesToFeatureCollection } from './geo.js'

const route = {
  id: 1,
  geometry: [[-90, 40], [-88, 41], [-86, 39]],
  checkpoints: [
    {
      lon: -90, lat: 40, mile: 0, eta: '2026-12-11T06:00:00+00:00',
      weather: { wind_mph: 12, gust_mph: 20, rain_in_hr: 0, snow_in_hr: 0 },
      risk: { level: 0, label: 'Low', main_factor: null },
    },
  ],
}

describe('geo helpers', () => {
  it('builds a LineString per route and keeps the route id', () => {
    const fc = routesToFeatureCollection([route])
    expect(fc.features[0].geometry.type).toBe('LineString')
    expect(fc.features[0].properties.routeId).toBe(1)
  })

  it('flattens checkpoint info into point properties', () => {
    const f = checkpointsToFeatureCollection([route]).features[0]
    expect(f.geometry.coordinates).toEqual([-90, 40])
    expect(f.properties).toMatchObject({ routeId: 1, level: 0, label: 'Low', factor: '', wind: 12 })
  })

  it('finds the box around every route', () => {
    expect(boundsOf([route])).toEqual([[-90, 39], [-86, 41]])
    expect(boundsOf([])).toBeNull()
  })
})
