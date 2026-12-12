// One place that knows what each risk level looks like.
// Index = level number from the backend: 0 Low ... 4 No Travel.
export const LEVELS = [
  { name: 'Low', color: '#2e7d32' },
  { name: 'Moderate', color: '#f9a825' },
  { name: 'High', color: '#ef6c00' },
  { name: 'Severe', color: '#c62828' },
  { name: 'No Travel', color: '#4a148c' },
]

export const levelColor = (level) => LEVELS[level]?.color ?? '#9e9e9e'
export const levelName = (level) => LEVELS[level]?.name ?? 'Unknown'

// MapLibre "expression": colours a map feature by its `level` property.
export const LEVEL_COLOR_EXPRESSION = [
  'match', ['get', 'level'],
  0, LEVELS[0].color,
  1, LEVELS[1].color,
  2, LEVELS[2].color,
  3, LEVELS[3].color,
  4, LEVELS[4].color,
  '#9e9e9e',
]

// Route lines: one colour per route so the three can be told apart.
export const ROUTE_COLORS = ['#1565c0', '#00838f', '#6a1b9a']
export const routeColor = (id) => ROUTE_COLORS[id % ROUTE_COLORS.length]
