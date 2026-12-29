import { expect, test } from '@playwright/test'
import { BOOKS, addToLibrary, openBookByIsbn, openFromHeader, registerUser } from './helpers.js'

test('vrnjena posoja se premakne v zgodovino', async ({ page }) => {
  await registerUser(page)
  await openBookByIsbn(page, BOOKS.dune)
  await addToLibrary(page, 'Bedroom')
  await openFromHeader(page, 'My library')

  const main = page.getByRole('main')
  const row = main.getByRole('listitem').filter({ hasText: BOOKS.dune.title })
  await row.getByRole('button', { name: 'Lend' }).click()
  await page.getByRole('dialog').getByLabel('Lent to').fill('Ana Novak')
  await page.getByRole('dialog').getByRole('button', { name: 'Save' }).click()
  await expect(row).toContainText('Lent to: Ana Novak')

  await main.getByRole('link', { name: 'Lent', exact: true }).click()
  await row.getByRole('button', { name: 'Mark as returned' }).click()
  await page.getByRole('dialog').getByRole('button', { name: 'Save' }).click()
  await expect(main.getByRole('heading', { name: 'History' })).toBeVisible()

  await page.reload()

  await expect(main.getByRole('heading', { name: 'History' })).toBeVisible()
  await expect(main.getByText('None of your books are lent right now.')).toBeVisible()
  await expect(row).toHaveCount(1)
  await expect(row).toContainText('Lent to Ana Novak')
  await expect(main.getByRole('button', { name: 'Mark as returned' })).toHaveCount(0)
})
