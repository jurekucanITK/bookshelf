// Pomozne funkcije za oceno in recenzijo (US-08)

// Vrednost drsnika ("3.75", "5") v obliko za API ("3.75", "5.00"):
// zaokrozi na korak 0.25 in omeji na 0-5, kot rating_check v bazi
export function toApiRating(value) {
  if (value === null || value === undefined || value === '') return null
  const number = Number(value)
  if (Number.isNaN(number)) return null
  const quarter = Math.round(number * 4) / 4
  return Math.min(5, Math.max(0, quarter)).toFixed(2)
}

export const REVIEW_MAX_LENGTH = 5000

// "3.50" -> "3.5", "5.00" -> "5"
export function formatRating(value) {
  if (value === null || value === undefined || value === '') return null
  return String(Number(value))
}

export function canReview(status) {
  return status === 'read'
}

// Steje kodne tocke (emoji je en znak), kot len v Pythonu in length v PostgreSQL
export function reviewCounter(text) {
  const used = [...(text ?? '')].length
  return { used, tooLong: used > REVIEW_MAX_LENGTH }
}

export function reviewPayload(rating, review) {
  return { rating: rating || null, review: (review ?? '').trim() || null }
}

export function reviewErrorMessage(error) {
  if (error?.status === 409 && error.detail === 'not_read') {
    return 'Only books you have read can be rated.'
  }
  if (error?.status === 422) {
    return 'Rating must be between 0 and 5 in steps of 0.25, and the review can have at most 5000 characters.'
  }
  return 'Could not save. Please try again.'
}
