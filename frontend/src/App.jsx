import { useState } from 'react'
import { Alert, AppBar, Box, Toolbar, Typography } from '@mui/material'
import TripForm from './components/TripForm.jsx'
import RouteCards from './components/RouteCards.jsx'
import RiskMap from './components/RiskMap.jsx'
import { analyzeTrip } from './api.js'

export default function App() {
  const [result, setResult] = useState(null)
  const [selectedId, setSelectedId] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  async function handleSubmit(payload) {
    setLoading(true)
    setError('')
    try {
      const data = await analyzeTrip(payload)
      setResult(data)
      setSelectedId(data.recommended_route_id)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <Box sx={{ height: '100vh', display: 'flex', flexDirection: 'column' }}>
      <AppBar position="static" elevation={0}>
        <Toolbar variant="dense">
          <Typography variant="h6" component="h1">Weather-Aware Truck Routing</Typography>
        </Toolbar>
      </AppBar>

      <Box sx={{ flex: 1, minHeight: 0, display: 'flex', flexDirection: { xs: 'column', md: 'row' } }}>
        <Box
          sx={{
            width: { md: 440 }, flexShrink: 0, overflowY: 'auto', p: 2,
            borderRight: { md: 1 }, borderColor: 'divider', bgcolor: 'background.paper',
          }}
        >
          <TripForm onSubmit={handleSubmit} loading={loading} />

          {error && <Alert severity="error" sx={{ mt: 2 }}>{error}</Alert>}

          {result && (
            <Box sx={{ mt: 2 }}>
              <Alert severity="success" sx={{ mb: 1.5 }}>
                <strong>Route {result.recommended_route_id + 1}</strong> is recommended. {result.recommendation_reason}
              </Alert>
              {result.warning && <Alert severity="warning" sx={{ mb: 1.5 }}>{result.warning}</Alert>}
              <RouteCards routes={result.routes} selectedId={selectedId} onSelect={setSelectedId} />
            </Box>
          )}
        </Box>

        <Box sx={{ flex: 1, minHeight: { xs: 420, md: 0 }, position: 'relative' }}>
          <RiskMap result={result} selectedId={selectedId} />
        </Box>
      </Box>
    </Box>
  )
}
