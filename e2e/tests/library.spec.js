import { expect, test } from '@playwright/test'
import { BOOKS, addToLibrary, openBookByIsbn, openFromHeader, registerUser } from './helpers.js'

test('knjiga, najdena po ISBN, je po dodajanju v knjiznici z lokacijo', async ({ page }) => {
  await registerUser(page)

  await openBookByIsbn(page, BOOKS.hobbit)
  await addToLibrary(page, 'Living room, shelf 2')
  await openFromHeader(page, 'My library')
  await expect(page.getByRole('heading', { name: 'My library' })).toBeVisible()

  await page.reload()

  const card = page.getByRole('main').getByRole('listitem').filter({ hasText: BOOKS.hobbit.title })
  await expect(card).toHaveCount(1)
  await expect(card).toContainText('Living room, shelf 2')
})
