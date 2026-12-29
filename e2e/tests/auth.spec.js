import { expect, test } from '@playwright/test'
import { openFromHeader, registerUser } from './helpers.js'

test('po odjavi knjiznica zahteva prijavo in se po njej odpre', async ({ page }) => {
  const user = await registerUser(page)

  await page.getByRole('button', { name: 'Log out' }).click()
  await expect(page.getByRole('banner').getByRole('link', { name: 'Log in' })).toBeVisible()
  await openFromHeader(page, 'My library')
  await expect(page).toHaveURL('/login')

  await page.getByLabel('Email').fill(user.email)
  await page.getByLabel('Password').fill(user.password)
  await page.getByRole('main').getByRole('button', { name: 'Log in' }).click()
  await expect(page).toHaveURL('/library')

  await page.reload()

  await expect(page).toHaveURL('/library')
  await expect(page.getByRole('heading', { name: 'My library' })).toBeVisible()
  await expect(page.getByRole('banner')).toContainText(user.username)
})
