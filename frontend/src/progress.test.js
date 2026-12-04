import { expect, it } from 'vitest'
import {
  canTrackProgress,
  editionChoices,
  editionLabel,
  isLastPage,
  progressErrorMessage,
  progressPayload,
  progressSummary,
} from './progress.js'

it('canTrackProgress dovoli napredek samo pri tekocem branju', () => {
  const open = { id: 1, finished_at: null }
  expect(canTrackProgress('reading', open)).toBe(true)
  expect(canTrackProgress('reading', { id: 1, finished_at: '2026-12-01' })).toBe(false)
  expect(canTrackProgress('reading', undefined)).toBe(false)
  expect(canTrackProgress('read', open)).toBe(false)
  expect(canTrackProgress('want_to_read', open)).toBe(false)
  expect(canTrackProgress(null, open)).toBe(false)
})

it('editionChoices zdruzi izdaje dela in izdajo branja brez podvojitev', () => {
  const tor = { id: 1, publisher: 'Tor' }
  const gollancz = { id: 2, publisher: 'Gollancz' }
  const pending = { id: 3, publisher: 'Self' }
  expect(editionChoices([tor, gollancz], gollancz)).toEqual([tor, gollancz])
  expect(editionChoices([tor], pending)).toEqual([tor, pending])
  expect(editionChoices([tor], null)).toEqual([tor])
  expect(editionChoices(undefined, pending)).toEqual([pending])
})

it('progressPayload brez vrednosti poslje samo izdajo', () => {
  expect(progressPayload(5, 'page', '')).toEqual({ edition_id: 5 })
  expect(progressPayload(5, 'percent', null)).toEqual({ edition_id: 5 })
  expect(progressPayload(undefined, 'page', '  ')).toEqual({ edition_id: null })
})

it('progressPayload poslje stran ali odstotek', () => {
  expect(progressPayload(5, 'page', '175')).toEqual({ edition_id: 5, page: 175 })
  expect(progressPayload(5, 'percent', '50')).toEqual({ edition_id: 5, percent: '50' })
  expect(progressPayload(null, 'page', 0)).toEqual({ edition_id: null, page: 0 })
})

it('progressSummary izracuna odstotek in preostale strani', () => {
  expect(progressSummary(175, 349)).toEqual({
    page: 175,
    total: 349,
    percent: 50,
    remaining: 174,
  })
  expect(progressSummary(0, 349).percent).toBe(0)
  expect(progressSummary(349, 349)).toMatchObject({ percent: 100, remaining: 0 })
})

it('progressSummary brez stevila strani vrne samo stran', () => {
  expect(progressSummary(120, null)).toEqual({
    page: 120,
    total: null,
    percent: null,
    remaining: null,
  })
  expect(progressSummary(null, 349)).toBeNull()
})

it('editionLabel opise izdajo z zalozbo, letom in stevilom strani', () => {
  expect(
    editionLabel({ publisher: 'Tor', publish_year: 2006, page_count: 541 }, 'Mistborn'),
  ).toBe('Tor, 2006 · 541 pages')
  expect(editionLabel({ title: 'Mistborn', format: 'ebook' }, 'Mistborn')).toBe(
    'Unknown publisher · E-book · pages unknown',
  )
  expect(editionLabel({ title: 'Il re', page_count: 600 }, 'Mistborn')).toBe(
    'Il re · Unknown publisher · 600 pages',
  )
})

it('isLastPage prepozna zadnjo stran samo pri znanem stevilu strani', () => {
  expect(isLastPage(349, 349)).toBe(true)
  expect(isLastPage(348, 349)).toBe(false)
  expect(isLastPage(349, null)).toBe(false)
  expect(isLastPage(null, null)).toBe(false)
})

it('progressErrorMessage prevede napake API v sporocila', () => {
  expect(progressErrorMessage({ status: 409, detail: 'not_reading' })).toBe(
    'You can only track progress while reading.',
  )
  expect(
    progressErrorMessage({
      status: 422,
      detail: 'Page cannot be greater than the number of pages',
    }),
  ).toBe('Page cannot be greater than the number of pages')
  expect(progressErrorMessage({ status: 422, detail: [] })).toMatch(/percent between 0 and 100/)
  expect(progressErrorMessage({ status: 500 })).toBe('Could not save. Please try again.')
})
