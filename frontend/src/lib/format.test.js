import { describe, expect, it } from 'vitest'
import { defaultDeparture, formatDuration, formatMiles, toLocalInputValue } from './format.js'

describe('format helpers', () => {
  it('formats durations', () => {
    expect(formatDuration(45 * 60)).toBe('45m')
    expect(formatDuration(3600)).toBe('1h 00m')
    expect(formatDuration(5 * 3600 + 7 * 60)).toBe('5h 07m')
  })

  it('formats miles with one decimal', () => {
    expect(formatMiles(12)).toBe('12.0 mi')
    expect(formatMiles(3.456)).toBe('3.5 mi')
  })

  it('writes local datetime-local values', () => {
    expect(toLocalInputValue(new Date(2026, 11, 11, 6, 5))).toBe('2026-12-11T06:05')
  })

  it('default departure is the next whole hour, at least one hour away', () => {
    expect(defaultDeparture(new Date(2026, 11, 11, 9, 20))).toBe('2026-12-11T10:00')
    expect(defaultDeparture(new Date(2026, 11, 11, 23, 30))).toBe('2026-12-12T00:00')
  })
})
