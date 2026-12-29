import { randomUUID } from 'node:crypto'
import { expect } from '@playwright/test'

export const BOOKS = {
  hobbit: { title: 'The Hobbit', isbn: '9780547928227', edition: 'Mariner Books, 2012 · Print · 300 pages', pages: 300 },
  dune: { title: 'Dune', isbn: '9780441172719', edition: 'Ace, 1990 · Print · 535 pages', pages: 535 },
  orwell: { title: '1984', isbn: '9780451524935', edition: 'Signet Classic, 1961 · Print · 328 pages', pages: 328 },
}

export async function registerUser(page) {
  const username = `e2e-${randomUUID().slice(0, 13)}`
  const user = { username, email: `${username}@example.com`, password: 'geslo-za-e2e' }

  await page.goto('/register')
  await page.getByLabel('Email').fill(user.email)
  await page.getByLabel('Password').fill(user.password)
  await page.getByLabel('Username').fill(user.username)
  await page.getByRole('button', { name: 'Create account' }).click()
  await expect(page.getByRole('banner')).toContainText(user.username)

  return user
}

export async function openBookByIsbn(page, book) {
  const search = page.getByRole('banner').getByRole('searchbox', { name: 'Search books' })
  await search.fill(book.isbn)
  await search.press('Enter')
  await page.getByRole('main').getByRole('link', { name: book.title }).click()
  await expect(page.getByRole('heading', { level: 1, name: book.title })).toBeVisible()
}

export async function addToLibrary(page, location) {
  await page.getByRole('button', { name: 'I own this' }).click()
  const dialog = page.getByRole('dialog')
  await dialog.getByLabel('Location (optional)').fill(location)
  await dialog.getByRole('button', { name: 'Save' }).click()
  await expect(page.getByRole('link', { name: 'Go to My library' })).toBeVisible()
}

export async function openFromHeader(page, name) {
  await page.getByRole('banner').getByRole('link', { name }).click()
}
