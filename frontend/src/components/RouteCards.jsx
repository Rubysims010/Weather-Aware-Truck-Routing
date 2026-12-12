import { Box, Card, CardActionArea, CardContent, Chip, Stack, Tooltip, Typography } from '@mui/material'
import { LEVELS, levelColor, routeColor } from '../lib/risk.js'
import { formatDuration, formatMiles, formatTime } from '../lib/format.js'

// A thin bar showing how a route's miles split across Low / Moderate / High / Severe / No Travel.
export function RiskBar({ milesByLevel }) {
  const total = LEVELS.reduce((sum, l) => sum + (milesByLevel[l.name] || 0), 0)
  if (!total) return null
  return (
    <Box sx={{ display: 'flex', height: 10, borderRadius: 5, overflow: 'hidden', bgcolor: 'grey.200' }}>
      {LEVELS.map((l) => {
        const miles = milesByLevel[l.name] || 0
        if (!miles) return null
        return (
          <Tooltip key={l.name} title={`${l.name}: ${formatMiles(miles)}`}>
            <Box sx={{ width: `${(miles / total) * 100}%`, bgcolor: l.color }} />
          </Tooltip>
        )
      })}
    </Box>
  )
}

function Metric({ label, value }) {
  return (
    <Box>
      <Typography variant="caption" color="text.secondary">{label}</Typography>
      <Typography variant="body2" sx={{ fontWeight: 600 }}>{value}</Typography>
    </Box>
  )
}

export default function RouteCards({ routes, selectedId, onSelect }) {
  const ordered = [...routes].sort((a, b) => a.rank - b.rank)
  return (
    <Stack spacing={1.5}>
      {ordered.map((r) => {
        const s = r.risk_summary
        const selected = r.id === selectedId
        const arrival = r.checkpoints[r.checkpoints.length - 1].eta
        return (
          <Card
            key={r.id}
            variant="outlined"
            sx={{ borderColor: selected ? routeColor(r.id) : 'divider', borderWidth: selected ? 2 : 1 }}
          >
            <CardActionArea onClick={() => onSelect(r.id)} aria-pressed={selected}>
              <CardContent>
                <Stack direction="row" spacing={1} sx={{ mb: 0.5, alignItems: 'center' }}>
                  <Box sx={{ width: 12, height: 12, borderRadius: '50%', bgcolor: routeColor(r.id) }} />
                  <Typography variant="subtitle1" sx={{ fontWeight: 700 }}>Route {r.id + 1}</Typography>
                  {r.recommended && <Chip label="Recommended" color="success" size="small" />}
                  <Box sx={{ flex: 1 }} />
                  <Chip
                    label={`Worst: ${s.worst_label}`}
                    size="small"
                    sx={{ bgcolor: levelColor(s.worst_level), color: 'common.white' }}
                  />
                </Stack>
                {r.summary && (
                  <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>via {r.summary}</Typography>
                )}
                <Stack direction="row" spacing={3} sx={{ mb: 1.5 }}>
                  <Metric label="Drive time" value={formatDuration(r.duration_seconds)} />
                  <Metric label="Distance" value={formatMiles(r.distance_miles)} />
                  <Metric label="Arrives" value={formatTime(arrival)} />
                </Stack>
                <RiskBar milesByLevel={s.miles_by_level} />
                <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mt: 0.75 }}>
                  {s.no_travel_miles > 0 && `No Travel ${formatMiles(s.no_travel_miles)} · `}
                  Severe {formatMiles(s.severe_miles)} · High {formatMiles(s.high_miles)} · Avg risk {s.avg_risk.toFixed(2)}
                </Typography>
                <Typography variant="caption" color="text.secondary">
                  {r.checkpoints.length} checkpoints, every {r.interval_miles} mi
                </Typography>
              </CardContent>
            </CardActionArea>
          </Card>
        )
      })}
    </Stack>
  )
}
