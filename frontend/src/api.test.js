import { afterEach, describe, expect, it, vi } from 'vitest'
import { analyzeTrip, extractError } from './api.js'

afterEach(() => vi.unstubAllGlobals())

describe('extractError', () => {
  it('uses our own error message', () => {
    expect(extractError({ error: 'Could not find a place called X' })).toBe('Could not find a place called X')
  })
  it('flattens Django field errors', () => {
    expect(extractError({ departure_time: ['Too far ahead.'], load_weight_lb: ['Bad'] }))
      .toBe('departure_time: Too far ahead. | load_weight_lb: Bad')
  })
  it('falls back to a generic message', () => {
    expect(extractError({})).toMatch(/something went wrong/i)
  })
})

describe('analyzeTrip', () => {
  it('returns the JSON on success', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: true, json: async () => ({ routes: [] }) }))
    await expect(analyzeTrip({})).resolves.toEqual({ routes: [] })
  })
  it('throws the server message on a 400', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: false, json: async () => ({ error: 'nope' }) }))
    await expect(analyzeTrip({})).rejects.toThrow('nope')
  })
  it('explains when the server is unreachable', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('failed')))
    await expect(analyzeTrip({})).rejects.toThrow(/cannot reach the server/i)
  })
})
