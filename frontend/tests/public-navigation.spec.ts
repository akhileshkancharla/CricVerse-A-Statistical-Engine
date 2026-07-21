import { expect, test } from '@playwright/test'

const playerItems = Array.from({ length: 11 }, (_, index) => ({ id: `player-${index + 1}`, name: `Player ${index + 1}` }))

test('public navigation exposes analytics workflows without internal identifiers', async ({ page }) => {
  await page.goto('/')
  await expect(page.getByRole('heading', { name: 'CricVerse: Beyond the Scorecard' })).toBeVisible()
  await page.getByRole('link', { name: /XI Lab/ }).click()
  await expect(page.getByRole('heading', { name: 'Tactical XI Lab' })).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Add the players available for this match' })).toBeVisible()
})

test('navigation exposes the Pressure Resistance Model explorer', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('link', { name: /PRM/ }).click()
  await expect(page.getByRole('heading', { name: 'Pressure Resistance Explorer' })).toBeVisible()
})

test('player landing route renders without requesting an empty player identifier', async ({ page }) => {
  await page.goto('/player')
  await expect(page.getByRole('heading', { name: 'Player Insight Hub' })).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Find a player to begin' })).toBeVisible()
})

test('PRM presents verified player metadata and doughnut-only comparison', async ({ page }) => {
  await page.route('**/api/v1/prs*', route => route.fulfill({ json: {
    algorithm_version: 'prs-v1',
    items: [
      { player_id: 'player-a', name: 'Player Alpha', batting_prs: 72.6, bowling_prs: 50.4, sample_balls: 4035, metadata: { role: 'All-rounder', batting_style: 'right-hand-bat', bowling_style: 'right-arm-fast' } },
      { player_id: 'player-b', name: 'Player Beta', batting_prs: 55.6, bowling_prs: 62.4, sample_balls: 75, metadata: { role: 'Bowler' } },
    ],
  } }))
  await page.goto('/prm')
  await expect(page.locator('.ring .score strong').first()).toHaveText('72.6')
  await expect(page.getByText('Batting PRS').first()).toBeVisible()
  await expect(page.locator('canvas')).toHaveCount(0)
  await page.getByLabel('Compare mode').check()
  await page.getByLabel('Compare with').fill('Player Beta')
  await page.getByLabel('Compare with').press('Enter')
  await expect(page.getByText('Player Beta').first()).toBeVisible()
  await expect(page.locator('.ring .score strong').nth(3)).toHaveText('62.4')
})

test('tactical workflow selects a public fixture and renders a recommendation', async ({ page }) => {
  await page.route('**/api/v1/teams*', route => route.fulfill({ json: { items: [{ id: 'team-a', name: 'Team A' }, { id: 'team-b', name: 'Team B' }] } }))
  await page.route('**/api/v1/venues*', route => route.fulfill({ json: { items: [{ id: 'venue-a', name: 'Venue A' }] } }))
  await page.route('**/api/v1/players*', route => route.fulfill({ json: { items: playerItems } }))
  await page.route('**/api/v1/tactical-xi/recommendations', route => route.fulfill({ json: {
    players: [{ player_id: 'player-1', name: 'Player 1', role: 'batter', selection_score: 88, metadata: {}, selection_reasons: ['versioned pressure score contributes to the ranking'], risks: [] }],
    squad_composition: { batter: 11 }, opposition_squad_supplied: 0, venue_conditions: { classification: 'balanced' }, caveats: [],
  } }))

  await page.goto('/tactical')
  await page.getByLabel('Team').fill('Team A')
  await page.getByLabel('Team').press('Enter')
  await page.getByLabel('Opposition').fill('Team B')
  await page.getByLabel('Opposition').press('Enter')
  await page.getByLabel('Venue').fill('Venue A')
  await page.getByLabel('Venue').press('Enter')
  const playerSearch = page.getByLabel('Find and add a player')
  for (let index = 0; index < 11; index += 1) {
    await playerSearch.fill('Player')
    await page.locator('.result-list button:not([disabled])').first().click()
  }
  await page.getByRole('button', { name: 'Build tactical XI' }).click()
  await expect(page.getByRole('heading', { name: 'Evidence-led ranking' })).toBeVisible()
  await expect(page.getByText('Player 1').first()).toBeVisible()
})
