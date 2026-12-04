import { expect, it } from 'vitest'
import {
  RATING_OPTIONS,
  canReview,
  formatRating,
  reviewCounter,
  reviewErrorMessage,
  reviewPayload,
} from './review.js'

it('canReview dovoli oceno samo pri statusu prebrano', () => {
  expect(canReview('read')).toBe(true)
  expect(canReview('reading')).toBe(false)
  expect(canReview('want_to_read')).toBe(false)
  expect(canReview(null)).toBe(false)
})

it('RATING_OPTIONS vsebuje ocene od 0 do 5 v korakih po 0.25', () => {
  expect(RATING_OPTIONS).toHaveLength(21)
  expect(RATING_OPTIONS[0]).toBe('0.00')
  expect(RATING_OPTIONS[15]).toBe('3.75')
  expect(RATING_OPTIONS[20]).toBe('5.00')
})

it('formatRating odstrani odvecne nicle', () => {
  expect(formatRating('3.50')).toBe('3.5')
  expect(formatRating('5.00')).toBe('5')
  expect(formatRating('0.00')).toBe('0')
  expect(formatRating('3.75')).toBe('3.75')
  expect(formatRating(null)).toBeNull()
})

it('reviewCounter steje znake in oznaci predolgo recenzijo', () => {
  expect(reviewCounter('')).toEqual({ used: 0, tooLong: false })
  expect(reviewCounter('a'.repeat(5000))).toEqual({ used: 5000, tooLong: false })
  expect(reviewCounter('a'.repeat(5001))).toEqual({ used: 5001, tooLong: true })
})

it('reviewCounter steje emoji kot en znak', () => {
  expect(reviewCounter('📚')).toEqual({ used: 1, tooLong: false })
})

it('reviewPayload prazno recenzijo in oceno poslje kot null', () => {
  expect(reviewPayload('', '   ')).toEqual({ rating: null, review: null })
  expect(reviewPayload('0.00', ' Good. ')).toEqual({ rating: '0.00', review: 'Good.' })
})

it('reviewErrorMessage prevede napake API v sporocila', () => {
  expect(reviewErrorMessage({ status: 409, detail: 'not_read' })).toBe(
    'Only books you have read can be rated.',
  )
  expect(reviewErrorMessage({ status: 422, detail: [] })).toMatch(/steps of 0.25/)
  expect(reviewErrorMessage({ status: 500 })).toBe('Could not save. Please try again.')
})
