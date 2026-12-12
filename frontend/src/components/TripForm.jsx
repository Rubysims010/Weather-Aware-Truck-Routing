import { useState } from 'react'
import { Box, Button, CircularProgress, MenuItem, Stack, TextField } from '@mui/material'
import { defaultDeparture } from '../lib/format.js'

export default function TripForm({ onSubmit, loading }) {
  const [origin, setOrigin] = useState('')
  const [destination, setDestination] = useState('')
  const [departure, setDeparture] = useState(defaultDeparture())
  const [weight, setWeight] = useState('42000')
  const [interval, setInterval] = useState('auto')
  const [errors, setErrors] = useState({})

  function validate() {
    const e = {}
    if (!origin.trim()) e.origin = 'Enter a starting place'
    if (!destination.trim()) e.destination = 'Enter a destination'
    if (!departure) e.departure = 'Pick a departure time'
    const w = Number(weight)
    if (weight === '' || !Number.isFinite(w) || w < 0 || w > 200000) {
      e.weight = 'Enter a weight between 0 and 200,000 lb'
    }
    setErrors(e)
    return Object.keys(e).length === 0
  }

  function handleSubmit(event) {
    event.preventDefault()
    if (!validate()) return
    const payload = {
      origin: origin.trim(),
      destination: destination.trim(),
      // The picker gives local time; the API wants an unambiguous UTC timestamp.
      departure_time: new Date(departure).toISOString(),
      load_weight_lb: Math.round(Number(weight)),
    }
    if (interval !== 'auto') payload.interval_miles = Number(interval)
    onSubmit(payload)
  }

  return (
    <Box component="form" onSubmit={handleSubmit} noValidate>
      <Stack spacing={2}>
        <TextField
          label="Origin"
          placeholder="e.g. Chicago, IL"
          value={origin}
          onChange={(e) => setOrigin(e.target.value)}
          error={!!errors.origin}
          helperText={errors.origin}
          size="small"
          fullWidth
        />
        <TextField
          label="Destination"
          placeholder="e.g. Denver, CO"
          value={destination}
          onChange={(e) => setDestination(e.target.value)}
          error={!!errors.destination}
          helperText={errors.destination}
          size="small"
          fullWidth
        />
        <TextField
          label="Departure (your local time)"
          type="datetime-local"
          value={departure}
          onChange={(e) => setDeparture(e.target.value)}
          error={!!errors.departure}
          helperText={errors.departure}
          size="small"
          fullWidth
          slotProps={{ inputLabel: { shrink: true } }}
        />
        <Stack direction="row" spacing={2}>
          <TextField
            label="Load weight (lb)"
            type="number"
            value={weight}
            onChange={(e) => setWeight(e.target.value)}
            error={!!errors.weight}
            helperText={errors.weight}
            size="small"
            fullWidth
            slotProps={{ htmlInput: { min: 0, max: 200000, step: 500 } }}
          />
          <TextField
            select
            label="Checkpoint spacing"
            value={interval}
            onChange={(e) => setInterval(e.target.value)}
            size="small"
            fullWidth
          >
            <MenuItem value="auto">Auto</MenuItem>
            <MenuItem value="10">Every 10 mi</MenuItem>
            <MenuItem value="25">Every 25 mi</MenuItem>
            <MenuItem value="50">Every 50 mi</MenuItem>
          </TextField>
        </Stack>
        <Button
          type="submit"
          variant="contained"
          size="large"
          disabled={loading}
          startIcon={loading ? <CircularProgress size={18} color="inherit" /> : null}
        >
          {loading ? 'Analyzing routes…' : 'Find safest route'}
        </Button>
      </Stack>
    </Box>
  )
}
