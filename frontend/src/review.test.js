import { expect, it } from 'vitest'
import {
  canReview,
  formatRating,
  reviewCounter,
  reviewErrorMessage,
  reviewPayload,
  toApiRating,
} from './review.js'

it('canReview dovoli oceno samo pri statusu prebrano', () => {
  expect(canReview('read')).toBe(true)
  expect(canReview('reading')).toBe(false)
  expect(canReview('want_to_read')).toBe(false)
  expect(canReview(null)).toBe(false)
})

it('toApiRating pretvori vrednost drsnika v oceno za API', () => {
  expect(toApiRating('3.75')).toBe('3.75')
  expect(toApiRating('0')).toBe('0.00')
  expect(toApiRating('5')).toBe('5.00')
  expect(toApiRating(null)).toBeNull()
  expect(toApiRating('')).toBeNull()
})

it('toApiRating zaokrozi na korak 0.25 in omeji na 0 do 5', () => {
  expect(toApiRating('3.3')).toBe('3.25')
  expect(toApiRating('3.4')).toBe('3.50')
  expect(toApiRating('5.25')).toBe('5.00')
  expect(toApiRating('-1')).toBe('0.00')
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
