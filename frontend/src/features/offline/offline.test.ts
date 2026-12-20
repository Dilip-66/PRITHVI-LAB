import { describe, it, expect } from "vitest";
import {
  enqueueOp,
  listPendingOps,
  markOpStatus,
  deleteSyncedOps,
  pendingCount,
  type PendingOp,
} from "./offline";

function buildOpInput(overrides: Partial<{
  id: string;
  entity_type: PendingOp["entity_type"];
  attempt_id: string;
  actor_id: string | null;
  created_at: string;
  payload: PendingOp["payload"];
  sync_status: PendingOp["sync_status"];
  local_revision: number;
  last_error: string;
}> = {}) {
  return {
    entity_type: "trial" as const,
    attempt_id: "attempt-1",
    actor_id: null,
    created_at: new Date().toISOString(),
    payload: { trial_number: 1, oscillations_count: 20, measured_time_s: 40.0 },
    sync_status: "pending" as const,
    local_revision: 1,
    ...overrides,
  };
}

describe("enqueueOp", () => {
  it("creates a pending op with auto-generated id and timestamps", async () => {
    const result = await enqueueOp(buildOpInput({ attempt_id: "att-enq-1" }));

    expect(result.id).toBeDefined();
    expect(result.entity_type).toBe("trial");
    expect(result.attempt_id).toBe("att-enq-1");
    expect(result.actor_id).toBeNull();
    expect(result.sync_status).toBe("pending");
    expect(result.local_revision).toBe(1);
    expect(result.created_at).toBeDefined();
  });

  it("stores actor_id when provided", async () => {
    const result = await enqueueOp(
      buildOpInput({ actor_id: "actor-abc", attempt_id: "att-enq-2" }),
    );

    expect(result.actor_id).toBe("actor-abc");
    expect(result.attempt_id).toBe("att-enq-2");
  });

  it("persists the op so it can be retrieved by attempt_id", async () => {
    const saved = await enqueueOp(
      buildOpInput({ attempt_id: "att-enq-3" }),
    );

    const fetched = await listPendingOps("att-enq-3");
    expect(fetched).toHaveLength(1);
    expect(fetched[0].id).toBe(saved.id);
    expect(fetched[0].actor_id).toBeNull();
  });

  it("returns empty array when no ops exist for attempt", async () => {
    const fetched = await listPendingOps("nonexistent-attempt");
    expect(fetched).toHaveLength(0);
  });

  it("filters by actor_id when provided", async () => {
    await enqueueOp(buildOpInput({ attempt_id: "att-enq-5", actor_id: "actor-a" }));
    await enqueueOp(buildOpInput({ attempt_id: "att-enq-5", actor_id: "actor-b" }));
    await enqueueOp(buildOpInput({ attempt_id: "att-enq-5", actor_id: null }));

    const actorAOps = await listPendingOps("att-enq-5", "actor-a");
    expect(actorAOps).toHaveLength(1);
    expect(actorAOps[0].actor_id).toBe("actor-a");

    const legacyOps = await listPendingOps("att-enq-5", null);
    expect(legacyOps).toHaveLength(1);
    expect(legacyOps[0].actor_id).toBeNull();

    const allOps = await listPendingOps("att-enq-5");
    expect(allOps).toHaveLength(3);
  });
});

describe("markOpStatus", () => {
  it("marks an op as synced", async () => {
    const saved = await enqueueOp(buildOpInput({ attempt_id: "att-mark-1" }));

    await markOpStatus(saved.id, "synced");

    const fetched = await listPendingOps("att-mark-1");
    expect(fetched[0].sync_status).toBe("synced");
  });

  it("marks an op as failed with error message", async () => {
    const saved = await enqueueOp(buildOpInput({ attempt_id: "att-mark-2" }));

    await markOpStatus(saved.id, "failed", "Network error");

    const fetched = await listPendingOps("att-mark-2");
    expect(fetched[0].sync_status).toBe("failed");
    expect(fetched[0].last_error).toBe("Network error");
  });

  it("returns gracefully when op does not exist", async () => {
    // Should not throw
    await markOpStatus("nonexistent-id", "synced");
  });
});

describe("deleteSyncedOps", () => {
  it("deletes only synced ops, preserving failed ones", async () => {
    await enqueueOp(
      buildOpInput({ attempt_id: "att-del-1", sync_status: "synced" }),
    );
    const failed = await enqueueOp(
      buildOpInput({ attempt_id: "att-del-1", sync_status: "failed" }),
    );

    await deleteSyncedOps("att-del-1");

    const remaining = await listPendingOps("att-del-1");
    expect(remaining).toHaveLength(1);
    expect(remaining[0].id).toBe(failed.id);
    expect(remaining[0].sync_status).toBe("failed");
  });
});

describe("pendingCount", () => {
  it("counts non-synced ops", async () => {
    await enqueueOp(
      buildOpInput({ attempt_id: "att-count-1", sync_status: "synced" }),
    );
    await enqueueOp(
      buildOpInput({ attempt_id: "att-count-1", sync_status: "pending" }),
    );
    await enqueueOp(
      buildOpInput({ attempt_id: "att-count-1", sync_status: "failed" }),
    );

    const count = await pendingCount("att-count-1");
    expect(count).toBe(2);
  });

  it("returns 0 when no ops exist", async () => {
    const count = await pendingCount("att-count-2");
    expect(count).toBe(0);
  });
});

describe("legacy entries without actor_id", () => {
  it("are preserved but not returned when filtering by actor_id", async () => {
    const legacy = await enqueueOp(
      buildOpInput({ attempt_id: "att-legacy-1", actor_id: null }),
    );
    const owned = await enqueueOp(
      buildOpInput({ attempt_id: "att-legacy-1", actor_id: "actor-x" }),
    );

    const legacyOps = await listPendingOps("att-legacy-1", null);
    expect(legacyOps).toHaveLength(1);
    expect(legacyOps[0].id).toBe(legacy.id);

    const ownedOps = await listPendingOps("att-legacy-1", "actor-x");
    expect(ownedOps).toHaveLength(1);
    expect(ownedOps[0].id).toBe(owned.id);
  });
});
