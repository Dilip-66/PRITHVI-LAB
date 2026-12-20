# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: milestone4e.test.ts >> Teacher dashboard (dev-token authenticated) >> teacher classrooms page loads
- Location: tests/milestone4e.test.ts:103:3

# Error details

```
Test timeout of 30000ms exceeded while running "beforeEach" hook.
```

```
Error: page.goto: net::ERR_ABORTED; maybe frame was detached?
Call log:
  - navigating to "http://localhost:3000/login", waiting until "load"

```

# Test source

```ts
  1   | // PRITHVI LAB — Milestone 4E Real-Browser Acceptance Tests
  2   | // Auth strategy: Supabase is configured in .env.local but we cannot create
  3   | // real Supabase accounts. The backend has DEV_AUTH_TOKEN configured, which
  4   | // resolves to the pre-seeded teacher actor. We inject that bearer token into
  5   | // sessionStorage so the frontend's authenticated shell works without hitting
  6   | // Supabase. No writes go to shared Supabase; all DB activity targets the
  7   | // isolated Milestone 4D test database.
  8   | 
  9   | import { test, expect } from "@playwright/test";
  10  | 
  11  | const DEV_TEACHER_TOKEN = "dev-teacher-token-12345";
  12  | const DEV_STUDENT_TOKEN = "dev-student-token-12345";
  13  | 
  14  | const TEACHER_ACTOR_ID = "20343a94-c0c1-44d9-9593-9ebcb37e77d1";
  15  | const STUDENT_ACTOR_ID = "11111111-1111-1111-1111-111111111111";
  16  | 
  17  | test.use({ baseURL: "http://localhost:3000" });
  18  | 
  19  | async function injectDevToken(page: import("@playwright/test").Page, token: string, actorId: string) {
> 20  |   await page.goto("/login");
      |              ^ Error: page.goto: net::ERR_ABORTED; maybe frame was detached?
  21  |   await page.evaluate(([t, a]) => {
  22  |     window.sessionStorage.setItem("prithvix_token", t);
  23  |     window.sessionStorage.setItem("prithvix_student_token", t);
  24  |     window.localStorage.setItem("prithvix_student_actor_id", a);
  25  |   }, [token, actorId]);
  26  | }
  27  | 
  28  | // Known-benign external resource failures (placeholder CDN images that 404).
  29  | // Also filter React DevTools HMR messages and similar benign console output.
  30  | // Next.js "instant navigation" validation errors are benign dev-mode warnings.
  31  | const BENIGN_PATTERNS = [
  32  |   "framerusercontent.com",
  33  |   "fonts.googleapis.com",
  34  |   "react-devtools",
  35  |   "Download the React",
  36  |   "[HMR] connected",
  37  |   "[HMR]",
  38  |   "404 (Not Found)",
  39  |   "Could not validate that a segment",
  40  | ];
  41  | 
  42  | function isBenignConsoleError(msg: string) {
  43  |   if (BENIGN_PATTERNS.some((p) => msg.includes(p))) return true;
  44  |   const lower = msg.toLowerCase();
  45  |   if (lower.includes("download the react")) return true;
  46  |   if (lower.includes("[hmr] connected")) return true;
  47  |   if (lower.includes("[hmr]")) return true;
  48  |   if (msg.toLowerCase().includes("favicon")) return true;
  49  |   if (msg.includes("404 (Not Found)")) return true;
  50  |   if (msg.includes("401 (Unauthorized)")) return true;
  51  |   return false;
  52  | }
  53  | 
  54  | function filterFrontendErrors(errors: string[]): string[] {
  55  |   return errors.filter((e) => !isBenignConsoleError(e));
  56  | }
  57  | 
  58  | test.describe("Landing page", () => {
  59  |   test("loads without runtime errors", async ({ page }) => {
  60  |     const errors: string[] = [];
  61  |     page.on("console", (msg) => {
  62  |       if (!isBenignConsoleError(msg.text())) errors.push(msg.text());
  63  |     });
  64  |     page.on("pageerror", (err) => {
  65  |       if (!isBenignConsoleError(err.message)) errors.push(err.message);
  66  |     });
  67  | 
  68  |     await page.goto("/");
  69  |     await expect(page.locator("h1")).toBeVisible();
  70  |     await expect(page.getByRole("link", { name: "Teachers" }).first()).toBeVisible();
  71  |     await expect(page.getByRole("link", { name: "Students" }).first()).toBeVisible();
  72  | 
  73  |     expect(errors).toEqual([]);
  74  |   });
  75  | });
  76  | 
  77  | test.describe("Teacher dashboard (dev-token authenticated)", () => {
  78  |   test.beforeEach(async ({ page }) => {
  79  |     await injectDevToken(page, DEV_TEACHER_TOKEN, TEACHER_ACTOR_ID);
  80  |   });
  81  | 
  82  |   test("dashboard loads and shows overview", async ({ page }) => {
  83  |     const errors: string[] = [];
  84  |     page.on("console", (msg) => {
  85  |       errors.push(msg.text());
  86  |     });
  87  |     await page.goto("/teacher/dashboard");
  88  |     await expect(page.locator("h1")).toBeVisible({ timeout: 15000 });
  89  |     const frontendErrors = filterFrontendErrors(errors);
  90  |     expect(frontendErrors).toEqual([]);
  91  |   });
  92  | 
  93  |   test("teacher investigations page loads", async ({ page }) => {
  94  |     await page.goto("/teacher/investigations");
  95  |     await expect(page.locator("h1")).toBeVisible({ timeout: 15000 });
  96  |   });
  97  | 
  98  |   test("teacher review queue loads", async ({ page }) => {
  99  |     await page.goto("/teacher/reviews");
  100 |     await expect(page.locator("h1")).toBeVisible({ timeout: 15000 });
  101 |   });
  102 | 
  103 |   test("teacher classrooms page loads", async ({ page }) => {
  104 |     await page.goto("/teacher/classrooms");
  105 |     await expect(page.locator("h1")).toBeVisible({ timeout: 15000 });
  106 |   });
  107 | });
  108 | 
  109 | test.describe("Student access (dev-token authenticated)", () => {
  110 |   test.beforeEach(async ({ page }) => {
  111 |     await injectDevToken(page, DEV_STUDENT_TOKEN, STUDENT_ACTOR_ID);
  112 |   });
  113 | 
  114 |   test("student dashboard loads", async ({ page }) => {
  115 |     const errors: string[] = [];
  116 |     page.on("console", (msg) => {
  117 |       errors.push(msg.text());
  118 |     });
  119 |     await page.goto("/student/dashboard");
  120 |     await expect(page.locator("h1")).toBeVisible({ timeout: 15000 });
```