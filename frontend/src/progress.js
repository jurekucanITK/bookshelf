// Pomozne funkcije za napredek branja (US-09)
import { FORMAT_LABELS } from './books.js'

// Napredek se vpisuje samo pri tekocem branju s statusom "trenutno berem"
export function canTrackProgress(status, session) {
  return status === 'reading' && Boolean(session) && session.finished_at === null
}

// { page, total, percent, remaining }; brez stevila strani so total, percent in
// remaining null, brez vpisane strani je rezultat null
export function progressSummary(currentPage, pageCount) {
  if (currentPage === null || currentPage === undefined) return null
  if (!pageCount) {
    return { page: currentPage, total: null, percent: null, remaining: null }
  }
  return {
    page: currentPage,
    total: pageCount,
    percent: Math.round((currentPage / pageCount) * 100),
    remaining: Math.max(0, pageCount - currentPage),
  }
}

// Zahteva za PUT /reading/{work_id}/progress; brez vrednosti se stran izbrise
export function progressPayload(editionId, mode, value) {
  const body = { edition_id: editionId ?? null }
  if (value === null || value === undefined || String(value).trim() === '') return body
  if (mode === 'percent') return { ...body, percent: String(value).trim() }
  return { ...body, page: Number(value) }
}

// Izdaje dela in izdaja branja (npr. iz knjiznice, se ni potrjena), brez podvojitev
export function editionChoices(bookEditions, sessionEdition) {
  const editions = [...(bookEditions ?? [])]
  if (sessionEdition && !editions.some((e) => e.id === sessionEdition.id)) {
    editions.push(sessionEdition)
  }
  return editions
}

// "Tor, 2006 · Print · 541 pages"; naslov izdaje samo, ce se razlikuje od dela
export function editionLabel(edition, workTitle) {
  const title = edition.title && edition.title !== workTitle ? edition.title : null
  const origin = [edition.publisher, edition.publish_year].filter(Boolean).join(', ')
  return [
    title,
    origin || 'Unknown publisher',
    FORMAT_LABELS[edition.format],
    edition.page_count ? `${edition.page_count} pages` : 'pages unknown',
  ]
    .filter(Boolean)
    .join(' · ')
}

export function isLastPage(page, pageCount) {
  return Boolean(pageCount) && page === pageCount
}

export function progressErrorMessage(error) {
  if (error?.status === 409 && error.detail === 'not_reading') {
    return 'You can only track progress while reading.'
  }
  if (error?.status === 422) {
    // Sporocila endpointa so berljiva; napake validacije sheme pridejo kot seznam
    return typeof error.detail === 'string'
      ? error.detail
      : 'Page must be 0 or more, and percent between 0 and 100.'
  }
  return 'Could not save. Please try again.'
}
