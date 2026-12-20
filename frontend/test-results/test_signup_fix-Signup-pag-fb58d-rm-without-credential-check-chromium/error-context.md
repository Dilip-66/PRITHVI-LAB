# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: test_signup_fix.test.ts >> Signup page shows form without credential check
- Location: tests/test_signup_fix.test.ts:3:1

# Error details

```
Test timeout of 30000ms exceeded.
```

```
Error: page.goto: net::ERR_ABORTED; maybe frame was detached?
Call log:
  - navigating to "http://localhost:3000/teacher/signup", waiting until "load"

```

# Test source

```ts
  1  | import { test, expect } from "@playwright/test";
  2  | 
  3  | test("Signup page shows form without credential check", async ({ page }) => {
  4  |   // No dev token injected - simulating unauthenticated visitor
> 5  |   await page.goto("/teacher/signup");
     |              ^ Error: page.goto: net::ERR_ABORTED; maybe frame was detached?
  6  |   
  7  |   // The signup form should be visible, not the "Checking your teacher credentials..." text
  8  |   const form = page.locator('form.t-card');
  9  |   await expect(form).toBeVisible({ timeout: 10000 });
  10 |   
  11 |   // Should NOT see the credential checking text
  12 |   const loading = page.locator('text=Checking your teacher credentials');
  13 |   await expect(loading).not.toBeVisible({ timeout: 5000 });
  14 |   
  15 |   // Should be on the signup page, not redirected
  16 |   await expect(page).toHaveURL(/.*\/teacher\/signup/);
  17 | });
  18 | 
```