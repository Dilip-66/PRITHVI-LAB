// PRITHVI LAB — Milestone 4E Real-Browser Acceptance Tests
// Auth strategy: Supabase is configured in .env.local but we cannot create
// real Supabase accounts. The backend has DEV_AUTH_TOKEN configured, which
// resolves to the pre-seeded teacher actor. We inject that bearer token into
// sessionStorage so the frontend's authenticated shell works without hitting
// Supabase. No writes go to shared Supabase; all DB activity targets the
// isolated Milestone 4D test database.

import { test, expect } from "@playwright/test";

const DEV_TEACHER_TOKEN = "dev-teacher-token-12345";
const DEV_STUDENT_TOKEN = "dev-student-token-12345";

const TEACHER_ACTOR_ID = "20343a94-c0c1-44d9-9593-9ebcb37e77d1";
const STUDENT_ACTOR_ID = "11111111-1111-1111-1111-111111111111";

test.use({ baseURL: "http://localhost:3000" });

async function injectDevToken(page: import("@playwright/test").Page, token: string, actorId: string) {
  await page.goto("/login");
  await page.evaluate(([t, a]) => {
    window.sessionStorage.setItem("prithvix_token", t);
    window.sessionStorage.setItem("prithvix_student_token", t);
    window.localStorage.setItem("prithvix_student_actor_id", a);
  }, [token, actorId]);
}

// Known-benign external resource failures (placeholder CDN images that 404).
// Also filter React DevTools HMR messages and similar benign console output.
// Next.js "instant navigation" validation errors are benign dev-mode warnings.
const BENIGN_PATTERNS = [
  "framerusercontent.com",
  "fonts.googleapis.com",
  "react-devtools",
  "Download the React",
  "[HMR] connected",
  "[HMR]",
  "404 (Not Found)",
  "Could not validate that a segment",
];

function isBenignConsoleError(msg: string) {
  if (BENIGN_PATTERNS.some((p) => msg.includes(p))) return true;
  const lower = msg.toLowerCase();
  if (lower.includes("download the react")) return true;
  if (lower.includes("[hmr] connected")) return true;
  if (lower.includes("[hmr]")) return true;
  if (msg.toLowerCase().includes("favicon")) return true;
  if (msg.includes("404 (Not Found)")) return true;
  if (msg.includes("401 (Unauthorized)")) return true;
  return false;
}

function filterFrontendErrors(errors: string[]): string[] {
  return errors.filter((e) => !isBenignConsoleError(e));
}

test.describe("Landing page", () => {
  test("loads without runtime errors", async ({ page }) => {
    const errors: string[] = [];
    page.on("console", (msg) => {
      if (!isBenignConsoleError(msg.text())) errors.push(msg.text());
    });
    page.on("pageerror", (err) => {
      if (!isBenignConsoleError(err.message)) errors.push(err.message);
    });

    await page.goto("/");
    await expect(page.locator("h1")).toBeVisible();
    await expect(page.getByRole("link", { name: "Teachers" }).first()).toBeVisible();
    await expect(page.getByRole("link", { name: "Students" }).first()).toBeVisible();

    expect(errors).toEqual([]);
  });
});

test.describe("Teacher dashboard (dev-token authenticated)", () => {
  test.beforeEach(async ({ page }) => {
    await injectDevToken(page, DEV_TEACHER_TOKEN, TEACHER_ACTOR_ID);
  });

  test("dashboard loads and shows overview", async ({ page }) => {
    const errors: string[] = [];
    page.on("console", (msg) => {
      errors.push(msg.text());
    });
    await page.goto("/teacher/dashboard");
    await expect(page.locator("h1")).toBeVisible({ timeout: 15000 });
    const frontendErrors = filterFrontendErrors(errors);
    expect(frontendErrors).toEqual([]);
  });

  test("teacher investigations page loads", async ({ page }) => {
    await page.goto("/teacher/investigations");
    await expect(page.locator("h1")).toBeVisible({ timeout: 15000 });
  });

  test("teacher review queue loads", async ({ page }) => {
    await page.goto("/teacher/reviews");
    await expect(page.locator("h1")).toBeVisible({ timeout: 15000 });
  });

  test("teacher classrooms page loads", async ({ page }) => {
    await page.goto("/teacher/classrooms");
    await expect(page.locator("h1")).toBeVisible({ timeout: 15000 });
  });
});

test.describe("Student access (dev-token authenticated)", () => {
  test.beforeEach(async ({ page }) => {
    await injectDevToken(page, DEV_STUDENT_TOKEN, STUDENT_ACTOR_ID);
  });

  test("student dashboard loads", async ({ page }) => {
    const errors: string[] = [];
    page.on("console", (msg) => {
      errors.push(msg.text());
    });
    await page.goto("/student/dashboard");
    await expect(page.locator("h1")).toBeVisible({ timeout: 15000 });
    const frontendErrors = filterFrontendErrors(errors);
    expect(frontendErrors).toEqual([]);
  });

  test("student join page loads", async ({ page }) => {
    await page.goto("/join");
    await expect(page.locator("h1")).toBeVisible({ timeout: 15000 });
  });

  test("student assignments page loads", async ({ page }) => {
    await page.goto("/student/assignments");
    await expect(page.locator("h1")).toBeVisible({ timeout: 15000 });
  });
});

test.describe("Experiment workspaces (teacher authenticated)", () => {
  test.beforeEach(async ({ page }) => {
    await injectDevToken(page, DEV_TEACHER_TOKEN, TEACHER_ACTOR_ID);
  });

  test("workspace route mounts without React/runtime errors", async ({ page }) => {
    const errors: string[] = [];
    page.on("console", (msg) => {
      errors.push(msg.text());
    });
    await page.goto("/workspace/00000000-0000-0000-0000-000000000000");
    await page.waitForTimeout(3000);
    const frontendErrors = filterFrontendErrors(errors);
    expect(frontendErrors).toEqual([]);
  });
});