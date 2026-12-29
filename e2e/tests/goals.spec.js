import { expect, test } from '@playwright/test'
import { BOOKS, openBookByIsbn, openFromHeader, registerUser } from './helpers.js'

test('prebrana knjiga poveca napredek letnega cilja', async ({ page }) => {
  await registerUser(page)

  await openFromHeader(page, 'My reading')
  await page.getByLabel('How many books do you want to read this year?').fill('5')
  await page.getByRole('button', { name: 'Save goal' }).click()
  await expect(page.getByRole('progressbar', { name: '0 of 5 books read' })).toBeVisible()

  await openBookByIsbn(page, BOOKS.hobbit)
  const readButton = page
    .getByRole('group', { name: 'Reading status' })
    .getByRole('button', { name: 'Read', exact: true })
  await readButton.click()
  await page.getByRole('dialog').getByRole('button', { name: 'Save' }).click()
  await expect(readButton).toHaveAttribute('aria-pressed', 'true')
  await openFromHeader(page, 'My reading')
  await expect(page.getByRole('progressbar', { name: '1 of 5 books read' })).toBeVisible()

  await page.reload()

  await expect(page.getByRole('progressbar', { name: '1 of 5 books read' })).toBeVisible()
})
