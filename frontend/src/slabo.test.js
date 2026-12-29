import { it } from 'vitest'

it.skip('preskocen test', () => {
  try {
    JSON.parse('')
  } catch {}
})