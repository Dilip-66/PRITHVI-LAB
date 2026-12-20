import { describe, it, expect, vi, beforeEach } from "vitest";
import {
  addTrialAuthed,
} from "@/lib/api";
import {
  flushPendingOps,
  flushOne,
} from "./sync";
import {
  enqueueOp,
  listPendingOps,
} from "./offline";
import { indexedDB } from "fake-indexeddb";

// Mock the API functions
vi.mock("@/lib/api", () => {
  class ApiError extends Error {
    constructor(message: string, public status: number) {
      super(message);
      this.status = status;
    }
  }
  return {
    addTrialAuthed: vi.fn(),
    savePredictionAuthed: vi.fn(),
    saveExplanationAuthed: vi.fn(),
    ApiError,
  };
});

const mockAddTrialAuthed = vi.mocked(addTrialAuthed);
const { ApiError } = await import("@/lib/api");

beforeEach(async () => {
  const dbNames = await indexedDB.databases();
  for (const db of dbNames) {
    if (db.name) {
      await indexedDB.deleteDatabase(db.name);
    }
  }
});

function buildTrialOp(overrides: Partial<{
  id: string;
  attempt_id: string;
  actor_id: string | null;
  trial_number: number;
  measured_time_s: number;
  sync_status: "pending" | "synced" | "failed" | "syncing";
}> = {}) {
  return enqueueOp({
    entity_type: "trial",
    attempt_id: overrides.attempt_id ?? "attempt-1",
    actor_id: overrides.actor_id ?? null,
    payload: {
      trial_number: overrides.trial_number ?? 1,
      oscillations_count: 20,
      measured_time_s: overrides.measured_time_s ?? 40.0,
    },
    sync_status: overrides.sync_status ?? "pending",
  });
}

describe("flushOne", () => {
  it("marks trial as synced when API succeeds", async () => {
    mockAddTrialAuthed.mockResolvedValue({} as never);

    const op = await buildTrialOp({ attempt_id: "att-flush-1" });
    const result = await flushOne(op, "token-123", "att-flush-1");

    expect(result).toBe("synced");
    expect(mockAddTrialAuthed).toHaveBeenCalledWith("att-flush-1", {
      oscillations_count: 20,
      measured_time_s: 40.0,
      trial_number: 1,
      observation_note: null,
    }, "token-123");
  });

  it("treats 409 as synced (duplicate)", async () => {
    const error = new ApiError("Duplicate", 409);
    mockAddTrialAuthed.mockRejectedValue(error);

    const op = await buildTrialOp({ attempt_id: "att-flush-2" });
    const result = await flushOne(op, "token-123", "att-flush-2");

    expect(result).toBe("synced");
  });

  it("marks as failed on other errors", async () => {
    const error = new ApiError("Network down", 500);
    mockAddTrialAuthed.mockRejectedValue(error);

    const op = await buildTrialOp({ attempt_id: "att-flush-3" });
    const result = await flushOne(op, "token-123", "att-flush-3");

    expect(result).toBe("failed");
  });
});

describe("flushPendingOps", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it("flushes multiple pending ops oldest-first", async () => {
    mockAddTrialAuthed.mockResolvedValue({} as never);

    await enqueueOp({
      entity_type: "trial",
      attempt_id: "att-flush-4",
      actor_id: "actor-x",
      payload: { trial_number: 2, oscillations_count: 20, measured_time_s: 40.0 },
      created_at: new Date("2024-01-02T00:00:00Z").toISOString(),
      sync_status: "pending",
      local_revision: 1,
    });
    await enqueueOp({
      entity_type: "trial",
      attempt_id: "att-flush-4",
      actor_id: "actor-x",
      payload: { trial_number: 1, oscillations_count: 20, measured_time_s: 30.0 },
      created_at: new Date("2024-01-01T00:00:00Z").toISOString(),
      sync_status: "pending",
      local_revision: 1,
    });

    const result = await flushPendingOps("att-flush-4", "token-123", "actor-x");

    expect(result.synced).toBe(2);
    expect(result.failed).toBe(0);
    expect(mockAddTrialAuthed.mock.calls[0][0]).toBe("att-flush-4");
    expect(mockAddTrialAuthed.mock.calls[0][1].trial_number).toBe(1);
    expect(mockAddTrialAuthed.mock.calls[1][1].trial_number).toBe(2);
  });

  it("skips already-synced ops", async () => {
    mockAddTrialAuthed.mockResolvedValue({} as never);

    await enqueueOp({
      entity_type: "trial",
      attempt_id: "att-flush-5",
      actor_id: "actor-x",
      payload: { trial_number: 1, oscillations_count: 20, measured_time_s: 40.0 },
      sync_status: "synced",
      local_revision: 1,
    });
    await enqueueOp({
      entity_type: "trial",
      attempt_id: "att-flush-5",
      actor_id: "actor-x",
      payload: { trial_number: 2, oscillations_count: 20, measured_time_s: 50.0 },
      sync_status: "pending",
      local_revision: 1,
    });

    const result = await flushPendingOps("att-flush-5", "token-123", "actor-x");

    expect(result.synced).toBe(2);
    expect(mockAddTrialAuthed).toHaveBeenCalledTimes(1);
  });

  it("stops flushing on first failure and preserves failed op", async () => {
    mockAddTrialAuthed
      .mockRejectedValueOnce(new ApiError("Down", 500))
      .mockResolvedValueOnce({} as never);

    await enqueueOp({
      entity_type: "trial",
      attempt_id: "att-fail-stop",
      actor_id: "actor-x",
      payload: { trial_number: 1, oscillations_count: 20, measured_time_s: 40.0 },
      sync_status: "pending",
      local_revision: 1,
    });
    await enqueueOp({
      entity_type: "trial",
      attempt_id: "att-fail-stop",
      actor_id: "actor-x",
      payload: { trial_number: 2, oscillations_count: 20, measured_time_s: 50.0 },
      sync_status: "pending",
      local_revision: 1,
    });

    const result = await flushPendingOps("att-fail-stop", "token-123", "actor-x");

    expect(result.synced).toBe(0);
    expect(result.failed).toBe(1);

    const remaining = await listPendingOps("att-fail-stop", "actor-x");
    expect(remaining).toHaveLength(2);
    expect(remaining[0].sync_status).toBe("failed");
    expect(remaining[1].sync_status).toBe("pending");
  });

  it("does not flush ops belonging to a different actor_id", async () => {
    mockAddTrialAuthed.mockResolvedValue({} as never);

    await enqueueOp({
      entity_type: "trial",
      attempt_id: "att-iso",
      actor_id: "actor-a",
      payload: { trial_number: 1, oscillations_count: 20, measured_time_s: 40.0 },
      sync_status: "pending",
      local_revision: 1,
    });
    await enqueueOp({
      entity_type: "trial",
      attempt_id: "att-iso",
      actor_id: "actor-b",
      payload: { trial_number: 2, oscillations_count: 20, measured_time_s: 50.0 },
      sync_status: "pending",
      local_revision: 1,
    });

    const result = await flushPendingOps("att-iso", "token-123", "actor-a");

    expect(result.synced).toBe(1);
    expect(mockAddTrialAuthed).toHaveBeenCalledTimes(1);
    expect(mockAddTrialAuthed.mock.calls[0][1].trial_number).toBe(1);

    const remaining = await listPendingOps("att-iso", "actor-b");
    expect(remaining).toHaveLength(1);
    expect(remaining[0].sync_status).toBe("pending");
  });

  it("does not auto-submit legacy ops without actor_id", async () => {
    mockAddTrialAuthed.mockResolvedValue({} as never);

    await enqueueOp({
      entity_type: "trial",
      attempt_id: "attempt-1",
      actor_id: null,
      payload: { trial_number: 1, oscillations_count: 20, measured_time_s: 40.0 },
      sync_status: "pending",
      local_revision: 1,
    });

    const result = await flushPendingOps("attempt-1", "token-123", "actor-x");

    expect(result.synced).toBe(0);
    expect(mockAddTrialAuthed).not.toHaveBeenCalled();

    const remaining = await listPendingOps("attempt-1");
    expect(remaining).toHaveLength(1);
    expect(remaining[0].actor_id).toBeNull();
  });
});
