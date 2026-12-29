import { expect, test } from '@playwright/test'
import { BOOKS, openBookByIsbn, registerUser } from './helpers.js'

test('branje do zadnje strani se zakljuci z oceno in recenzijo', async ({ page }) => {
  const book = BOOKS.orwell
  await registerUser(page)
  await openBookByIsbn(page, book)

  const dialog = page.getByRole('dialog')
  const status = page.getByRole('group', { name: 'Reading status' })
  await status.getByRole('button', { name: 'Currently reading' }).click()
  await expect(dialog.getByRole('heading', { name: 'Started reading' })).toBeVisible()
  await dialog.getByRole('button', { name: 'Save' }).click()

  const edition = page.getByRole('combobox', { name: 'Edition' })
  await edition.selectOption({ label: book.edition })
  await expect(page.getByRole('button', { name: '%' })).toBeEnabled()
  await page.getByLabel('Current page').fill(String(book.pages))
  await page.getByRole('button', { name: 'Save' }).click()

  await expect(dialog.getByRole('heading', { name: 'You reached the last page' })).toBeVisible()
  await dialog.getByRole('button', { name: 'Save' }).click()
  await expect(status.getByRole('button', { name: 'Read', exact: true })).toHaveAttribute(
    'aria-pressed',
    'true',
  )

  await page.getByRole('button', { name: 'Rate and review' }).click()
  await page.getByRole('slider', { name: 'Rating' }).fill('4.5')
  await page.getByLabel('Review (optional)').fill('Still relevant.')
  await page.getByRole('button', { name: 'Save' }).click()
  await expect(page.getByLabel('Rating 4.5 out of 5')).toBeVisible()

  await page.reload()

  await expect(status.getByRole('button', { name: 'Read', exact: true })).toHaveAttribute(
    'aria-pressed',
    'true',
  )
  await expect(page.getByText('Your readings (1)')).toBeVisible()
  await expect(page.getByLabel('Rating 4.5 out of 5')).toBeVisible()
  await expect(page.getByText('Still relevant.')).toBeVisible()
})
