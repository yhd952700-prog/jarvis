# e2e-testing (continued)

## Test Report Template

```markdown
# E2E Test Report

**Date:** YYYY-MM-DD HH:MM
**Duration:** Xm Ys
**Status:** PASSING / FAILING

## Summary
- Total: X | Passed: Y (Z%) | Failed: A | Flaky: B | Skipped: C

## Failed Tests

### test-name
**File:** `tests/e2e/feature.spec.ts:45`
**Error:** Expected element to be visible
**Screenshot:** artifacts/playwright/<test>/test-failed-1.png
**Recommended Fix:** [description]

## Artifacts (only captures enabled for this run)
- HTML Report: playwright-report/index.html
- Screenshots: artifacts/*.png
- Videos: artifacts/playwright/<test>/*.webm
- Traces: artifacts/playwright/<test>/*.zip
```

## Wallet / Web3 Testing

Use an in-browser provider stub and a stubbed application backend. This
example exercises UI connection with a synthetic account and no real wallet.

```typescript
test('wallet connection', async ({ page, context }) => {
  // Mock wallet provider
  await context.addInitScript(() => {
    window.ethereum = {
      isMetaMask: true,
      request: async ({ method }) => {
        if (method === 'eth_requestAccounts')
          return ['0x1234567890123456789012345678901234567890']
        if (method === 'eth_chainId') return '0x7a69'
        throw new Error('Unexpected request to the wallet stub')
      }
    }
  })

  await page.goto('/')
  await page.locator('[data-testid="connect-wallet"]').click()
  await expect(page.locator('[data-testid="wallet-address"]')).toContainText('0x1234')
})
```

## Financial / Critical Flow Testing

Have the dedicated fixture expose its test identity and run ID from
`/__e2e/identity`. Supply the same unique `E2E_RUN_ID` to the fixture and
test runner. Stub the ledger and settlement providers. Use the fake backend
state for any confirmation assertions.

```typescript
test('shows a trade preview using a synthetic market', async ({ page, baseURL }) => {
  const runId = process.env.E2E_RUN_ID
  if (baseURL !== 'http://127.0.0.1:3000' || !runId) {
    throw new Error('Expected this run\'s local synthetic fixture')
  }
  const identity = await page.request.get('/__e2e/identity', { maxRedirects: 0 })
  expect(identity.status()).toBe(200)
  expect(await identity.json()).toMatchObject({
    environment: 'synthetic-e2e',
    runId,
    ledger: 'stub',
  })

  await page.goto('/markets/test-market')
  await expect(page).toHaveURL(baseURL + '/markets/test-market')
  await page.locator('[data-testid="position-yes"]').click()
  await page.locator('[data-testid="trade-amount"]').fill('1.0')

  // Verify preview
  const preview = page.locator('[data-testid="trade-preview"]')
  await expect(preview).toContainText('1.0')
})
```
