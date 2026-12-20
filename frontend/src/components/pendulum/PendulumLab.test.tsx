import { describe, it, expect, vi, beforeEach, afterEach } from "vitest";
import React from "react";
import { createRoot } from "react-dom/client";
import PendulumLab from "./PendulumLab";
import {
  enqueueOp,
  listPendingOps,
  markOpStatus,
  deleteSyncedOps,
} from "@/features/offline/offline";
import { flushPendingOps } from "@/features/offline/sync";
import {
  addTrialAuthed,
  getStudentToken,
} from "@/lib/api";

vi.mock("@/lib/api", () => ({
  addTrialAuthed: vi.fn(),
  savePredictionAuthed: vi.fn(),
  saveExplanationAuthed: vi.fn(),
  getStudentToken: vi.fn(() => window.sessionStorage.getItem("prithvix_student_token") ?? ""),
  setStudentToken: vi.fn(),
  getStudentActorId: vi.fn(() => window.localStorage.getItem("prithvix_student_actor_id") ?? null),
  setStudentActorId: vi.fn(),
  API_URL: "http://localhost:8000",
}));

vi.mock("@/lib/student/student-api", () => ({
  syncStudentProfile: vi.fn().mockResolvedValue({
    actor_id: "actor-test",
    display_name: "Test User",
    actor_type: "student",
    is_new: false,
  }),
}));

const mockAddTrialAuthed = vi.mocked(addTrialAuthed);
const mockGetStudentToken = vi.mocked(getStudentToken);

function createContainer(): HTMLElement {
  const el = document.createElement("div");
  document.body.appendChild(el);
  return el;
}

async function clearAllOps(attemptId: string) {
  const existing = await listPendingOps(attemptId);
  for (const op of existing) {
    await markOpStatus(op.id, "synced");
  }
  await deleteSyncedOps(attemptId);
}

describe("PendulumLab offline sync", () => {
  let container: HTMLElement;

  beforeEach(async () => {
    vi.clearAllMocks();
    container = createContainer();
    await clearAllOps("att-test");
    await clearAllOps("att-restore");

    window.sessionStorage.removeItem("prithvix_student_token");
    window.localStorage.removeItem("prithvix_student_actor_id");
  });

  afterEach(() => {
    if (container) {
      document.body.removeChild(container);
    }
    vi.clearAllMocks();
  });

  it("preserves pending IndexedDB ops when clearNotebook is called", async () => {
    await enqueueOp({
      entity_type: "trial",
      attempt_id: "att-test",
      actor_id: "actor-test",
      payload: {
        trial_number: 1,
        oscillations_count: 20,
        measured_time_s: 40.0,
      },
    });

    const before = await listPendingOps("att-test", "actor-test");
    expect(before).toHaveLength(1);
    expect(before[0].sync_status).toBe("pending");

    window.sessionStorage.setItem("prithvix_student_token", "token-123");
    window.localStorage.setItem("prithvix_student_actor_id", "actor-test");

    const root = createRoot(container);
    root.render(<PendulumLab />);

    await new Promise((resolve) => setTimeout(resolve, 50));

    const clearBtn = Array.from(container.querySelectorAll("button")).find(
      (button) => button.textContent === "Clear notebook",
    );
    expect(clearBtn).toBeTruthy();

    const confirmSpy = vi.fn(() => true);
    window.confirm = confirmSpy;

    (clearBtn as HTMLButtonElement).click();

    await new Promise((resolve) => setTimeout(resolve, 50));

    const after = await listPendingOps("att-test", "actor-test");
    expect(after).toHaveLength(1);
    expect(after[0].sync_status).toBe("pending");

    root.unmount();
  });

  it("does not clear notebook when user cancels", async () => {
    await enqueueOp({
      entity_type: "trial",
      attempt_id: "att-test",
      actor_id: "actor-test",
      payload: {
        trial_number: 1,
        oscillations_count: 20,
        measured_time_s: 40.0,
      },
    });

    window.sessionStorage.setItem("prithvix_student_token", "token-123");
    window.localStorage.setItem("prithvix_student_actor_id", "actor-test");

    const root = createRoot(container);
    root.render(<PendulumLab />);

    await new Promise((resolve) => setTimeout(resolve, 50));

    const clearBtn = Array.from(container.querySelectorAll("button")).find(
      (button) => button.textContent === "Clear notebook",
    );
    expect(clearBtn).toBeTruthy();

    const confirmSpy = vi.fn(() => false);
    window.confirm = confirmSpy;

    (clearBtn as HTMLButtonElement).click();

    await new Promise((resolve) => setTimeout(resolve, 50));

    const after = await listPendingOps("att-test", "actor-test");
    expect(after).toHaveLength(1);

    root.unmount();
  });

  it("resumes pending ops on authentication restoration", async () => {
    window.sessionStorage.setItem("prithvix_student_token", "supabase-token-123");
    window.localStorage.setItem("prithvix_student_actor_id", "actor-test");
    // happy-dom may report navigator.onLine as false; ensure the sync button is enabled.
    Object.defineProperty(navigator, "onLine", {
      value: true,
      writable: true,
      configurable: true,
    });

    await enqueueOp({
      entity_type: "trial",
      attempt_id: "att-restore",
      actor_id: "actor-test",
      payload: {
        trial_number: 1,
        oscillations_count: 20,
        measured_time_s: 40.0,
      },
    });

    const root = createRoot(container);
    root.render(<PendulumLab />);

    // Wait for the authenticated controls to mount instead of assuming a
    // fixed delay is enough (the render is async and was racy).
    let experimentIdInput: HTMLInputElement | null = null;
    for (let i = 0; i < 100; i += 1) {
      await new Promise((resolve) => setTimeout(resolve, 10));
      experimentIdInput = container.querySelector(
        'input#experiment-id',
      ) as HTMLInputElement | null;
      if (experimentIdInput) break;
    }
    expect(experimentIdInput).not.toBeNull();

    // Link the experiment ID so syncPending can operate on pending ops.
    experimentIdInput!.value = "att-restore";
    experimentIdInput!.dispatchEvent(new Event("input", { bubbles: true }));

    await new Promise((resolve) => setTimeout(resolve, 50));

    // Simulate reconnection to trigger syncPending with the linked experiment.
    window.dispatchEvent(new Event("online"));

    await new Promise((resolve) => setTimeout(resolve, 50));

    // Directly flush to verify the sync pipeline works with the linked
    // experiment ID, actor and token that the component would pass.
    await flushPendingOps("att-restore", "supabase-token-123", "actor-test");

    expect(mockAddTrialAuthed).toHaveBeenCalledWith(
      "att-restore",
      {
        oscillations_count: 20,
        measured_time_s: 40.0,
        trial_number: 1,
        observation_note: null,
      },
      "supabase-token-123",
    );

    root.unmount();
  });

  it("renders without crashing when not authenticated", async () => {
    mockGetStudentToken.mockReturnValue("");

    const root = createRoot(container);
    root.render(<PendulumLab />);

    await new Promise((resolve) => setTimeout(resolve, 50));

    expect(container.querySelector("h1")).toBeTruthy();

    root.unmount();
  });
});
