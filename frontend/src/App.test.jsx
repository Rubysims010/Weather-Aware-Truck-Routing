import { afterEach, describe, expect, it, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { ThemeProvider } from '@mui/material'
import theme from './theme.js'
import App from './App.jsx'

// The real map needs WebGL, which a test browser does not have, so use a stand-in.
vi.mock('./components/RiskMap.jsx', () => ({
  default: ({ result, selectedId }) => (
    <div data-testid="map">{result ? `map with ${result.routes.length} routes, selected ${selectedId}` : 'empty map'}</div>
  ),
}))

function cp(mile, level) {
  return {
    lon: -90, lat: 40, mile, eta: '2026-12-11T06:00:00+00:00',
    weather: { wind_mph: 10, gust_mph: 15, rain_in_hr: 0, snow_in_hr: 0 },
    risk: { level, label: 'Low', main_factor: null },
  }
}

function route(id, rank, severe) {
  return {
    id, rank, recommended: rank === 1, summary: `Road ${id}`, distance_miles: 100, duration_seconds: 7200,
    interval_miles: 25, geometry: [[-90, 40], [-89, 41]], checkpoints: [cp(0, 0), cp(100, 0)],
    risk_summary: {
      miles_by_level: { Low: 100 - severe, Moderate: 0, High: 0, Severe: severe, 'No Travel': 0 },
      no_travel_miles: 0, severe_miles: severe, high_miles: 0, avg_risk: 0.5, worst_level: severe ? 3 : 0,
      worst_label: severe ? 'Severe' : 'Low', duration_seconds: 7200,
    },
  }
}

const RESPONSE = {
  origin: [-90, 40], destination: [-89, 41], recommended_route_id: 1,
  recommendation_reason: 'Recommended for fewest Severe miles: 0.0 mi vs 40.0 mi on the next-best route.',
  warning: null, routes: [route(0, 2, 40), route(1, 1, 0)],
}

function renderApp() {
  return render(<ThemeProvider theme={theme}><App /></ThemeProvider>)
}

afterEach(() => vi.unstubAllGlobals())

describe('App', () => {
  it('asks for missing fields instead of calling the API', async () => {
    const fetchMock = vi.fn()
    vi.stubGlobal('fetch', fetchMock)
    renderApp()
    await userEvent.click(screen.getByRole('button', { name: /find safest route/i }))
    expect(screen.getByText(/enter a starting place/i)).toBeInTheDocument()
    expect(screen.getByText(/enter a destination/i)).toBeInTheDocument()
    expect(fetchMock).not.toHaveBeenCalled()
  })

  it('sends the trip, then shows the recommendation and selects that route', async () => {
    const fetchMock = vi.fn().mockResolvedValue({ ok: true, json: async () => RESPONSE })
    vi.stubGlobal('fetch', fetchMock)
    renderApp()

    await userEvent.type(screen.getByLabelText(/origin/i), 'Chicago, IL')
    await userEvent.type(screen.getByLabelText(/destination/i), 'Denver, CO')
    await userEvent.click(screen.getByRole('button', { name: /find safest route/i }))

    expect(await screen.findByText(/fewest Severe miles/i)).toBeInTheDocument()
    expect(screen.getByText('Recommended')).toBeInTheDocument()
    expect(screen.getByTestId('map')).toHaveTextContent('map with 2 routes, selected 1')

    const body = JSON.parse(fetchMock.mock.calls[0][1].body)
    expect(body).toMatchObject({ origin: 'Chicago, IL', destination: 'Denver, CO', load_weight_lb: 42000 })
    expect(body.departure_time).toMatch(/Z$/)
    expect(body.interval_miles).toBeUndefined()
  })

  it('lets the user select another route', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: true, json: async () => RESPONSE }))
    renderApp()
    await userEvent.type(screen.getByLabelText(/origin/i), 'A')
    await userEvent.type(screen.getByLabelText(/destination/i), 'B')
    await userEvent.click(screen.getByRole('button', { name: /find safest route/i }))
    await screen.findByText('Recommended')
    await userEvent.click(screen.getByText('Route 1'))
    expect(screen.getByTestId('map')).toHaveTextContent('selected 0')
  })

  it('shows the server error', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: false, json: async () => ({ error: 'Could not find a place called Zzz' }) }))
    renderApp()
    await userEvent.type(screen.getByLabelText(/origin/i), 'Zzz')
    await userEvent.type(screen.getByLabelText(/destination/i), 'B')
    await userEvent.click(screen.getByRole('button', { name: /find safest route/i }))
    expect(await screen.findByText(/could not find a place called zzz/i)).toBeInTheDocument()
  })
})
