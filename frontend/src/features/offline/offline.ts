/**
 * Local-first persistence for the investigation workspace.
 *
 * Every record gets a stable UUID, a local revision and a sync status.
 * Physical trials are append-only: replays use the client-chosen trial
 * number and the server rejects duplicates, which we treat as already
 * synced. Predictions and explanations are last-writer-replace but are
 * only ever overwritten by the same group, in order, on the same device.
 *
 * Nothing is ever deleted because a browser refreshed or the network
 * dropped; unsynced records stay pending until the server acknowledges.
 */

export type SyncStatus = "pending" | "syncing" | "synced" | "failed";

export interface PendingOp {
  id: string;
  entity_type:
    | "prediction"
    | "trial"
    | "explanation"
    | "measurement_prediction"
    | "measurement_reading"
    | "measurement_configuration"
    | "calorimetry_configuration"
    | "calorimetry_prediction"
    | "calorimetry_observation"
    | "bisection_prediction"
    | "bisection_run";
  attempt_id: string;
  actor_id: string | null;
  created_at: string;
  payload:
    | PredictionPayload
    | TrialPayload
    | ExplanationPayload
    | MeasurementPredictionPayload
    | MeasurementReadingPayload
    | MeasurementConfigurationPayload
    | CalorimetryConfigurationPayload
    | CalorimetryPredictionPayload
    | CalorimetryObservationPayload
    | BisectionPredictionPayload
    | BisectionRunPayload;
  sync_status: SyncStatus;
  local_revision: number;
  last_error?: string;
}

export interface PredictionPayload {
  predicted_period_s: number | null;
  explanation: string | null;
  confidence: number | null;
}

export interface TrialPayload {
  trial_number: number;
  oscillations_count: number;
  measured_time_s: number;
  observation_note?: string | null;
}

export interface ExplanationPayload {
  explanation: string;
}

export interface MeasurementReadingPayload {
  trial_number: number;
  main_scale_reading_mm: number;
  scale_division: number;
  note?: string | null;
}

export interface MeasurementPredictionPayload {
  predicted_value_mm: number;
  explanation: string | null;
  confidence: number | null;
}

export interface MeasurementConfigurationPayload {
  unit?: string;
  zero_error_mm?: number;
  main_scale_division_mm?: number;
  vernier_divisions?: number;
  pitch_mm?: number;
  thimble_divisions?: number;
  max_range_mm?: number | null;
}

export interface CalorimetryConfigurationPayload {
  solution_mass_g?: number;
  specific_heat_capacity_j_g_k?: number;
  calorimeter_heat_capacity_j_k?: number;
  acid_concentration_mol_l?: number;
  acid_volume_ml?: number;
  base_concentration_mol_l?: number;
  base_volume_ml?: number;
}

export interface CalorimetryPredictionPayload {
  predicted_molar_enthalpy_kj_mol: number;
  explanation: string | null;
  confidence: number | null;
}

export interface CalorimetryObservationPayload {
  trial_number: number;
  initial_temperature_c: number;
  final_temperature_c: number;
  note?: string | null;
}

export interface BisectionPredictionPayload {
  predicted_root: number;
  explanation: string | null;
  confidence: number | null;
}

export interface BisectionRunPayload {
  expression: string;
  lower_bound: number;
  upper_bound: number;
  tolerance: number;
  max_iterations: number;
}

export interface WorkspaceMirror {
  attempt_id: string;
  cached_at: string;
  snapshot: unknown;
}

const DB_NAME = "prithvix-investigation";
const DB_VERSION = 1;

function openDatabase(): Promise<IDBDatabase> {
  return new Promise((resolve, reject) => {
    const request = indexedDB.open(DB_NAME, DB_VERSION);
    request.onupgradeneeded = () => {
      const db = request.result;
      if (!db.objectStoreNames.contains("pending_ops")) {
        const store = db.createObjectStore("pending_ops", { keyPath: "id" });
        store.createIndex("by_attempt", "attempt_id", { unique: false });
      }
      if (!db.objectStoreNames.contains("mirror")) {
        db.createObjectStore("mirror", { keyPath: "attempt_id" });
      }
    };
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error ?? new Error("IndexedDB unavailable."));
  });
}

async function withStore<T>(
  storeName: "pending_ops" | "mirror",
  mode: IDBTransactionMode,
  run: (store: IDBObjectStore) => IDBRequest<T>,
): Promise<T> {
  const db = await openDatabase();
  return new Promise<T>((resolve, reject) => {
    const transaction = db.transaction(storeName, mode);
    const store = transaction.objectStore(storeName);
    const request = run(store);
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error ?? new Error("IndexedDB request failed."));
    transaction.oncomplete = () => db.close();
    transaction.onerror = () => {
      db.close();
      reject(transaction.error ?? new Error("IndexedDB transaction failed."));
    };
  });
}

export function newStableId(): string {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return crypto.randomUUID();
  }
  // RFC4122 v4 fallback for older browsers.
  return "xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx".replace(/[xy]/g, (char) => {
    const random = Math.random() * 16;
    const value = char === "x" ? random : (random & 0x3) | 0x8;
    return Math.floor(value).toString(16);
  });
}

/* --------------------------------------------------------------- */
/* Pending operations                                               */
/* --------------------------------------------------------------- */

export async function enqueueOp(
  op: Omit<
    PendingOp,
    "id" | "created_at" | "sync_status" | "local_revision" | "actor_id"
  > &
    Partial<
      Pick<
        PendingOp,
        "id" | "created_at" | "sync_status" | "local_revision" | "actor_id"
      >
    >,
): Promise<PendingOp> {
  const record: PendingOp = {
    id: op.id ?? newStableId(),
    entity_type: op.entity_type,
    attempt_id: op.attempt_id,
    actor_id: op.actor_id ?? null,
    created_at: op.created_at ?? new Date().toISOString(),
    payload: op.payload,
    sync_status: op.sync_status ?? "pending",
    local_revision: op.local_revision ?? 1,
    last_error: op.last_error,
  };
  await withStore("pending_ops", "readwrite", (store) => store.put(record));
  return record;
}

export async function listPendingOps(
  attemptId: string,
  actorId?: string | null,
): Promise<PendingOp[]> {
  const db = await openDatabase();
  return new Promise((resolve, reject) => {
    const transaction = db.transaction("pending_ops", "readonly");
    const index = transaction.objectStore("pending_ops").index("by_attempt");
    const request = index.getAll(attemptId);
    request.onsuccess = () => {
      let rows = (request.result as PendingOp[]) ?? [];
      rows.sort((a, b) => a.created_at.localeCompare(b.created_at));
      if (actorId !== undefined) {
        rows = rows.filter((row) => row.actor_id === actorId);
      }
      resolve(rows);
    };
    request.onerror = () => reject(request.error);
    transaction.oncomplete = () => db.close();
  });
}

export async function markOpStatus(
  id: string,
  syncStatus: SyncStatus,
  lastError?: string,
): Promise<void> {
  const db = await openDatabase();
  return new Promise((resolve, reject) => {
    const transaction = db.transaction("pending_ops", "readwrite");
    const store = transaction.objectStore("pending_ops");
    const getRequest = store.get(id);
    getRequest.onsuccess = () => {
      const existing = getRequest.result as PendingOp | undefined;
      if (!existing) {
        resolve();
        return;
      }
      store.put({ ...existing, sync_status: syncStatus, last_error: lastError });
    };
    getRequest.onerror = () => reject(getRequest.error);
    transaction.oncomplete = () => { db.close(); resolve(); };
    transaction.onerror = () => { db.close(); reject(transaction.error); };
  });
}

export async function deleteSyncedOps(attemptId: string): Promise<void> {
  const ops = await listPendingOps(attemptId);
  const db = await openDatabase();
  return new Promise((resolve, reject) => {
    const transaction = db.transaction("pending_ops", "readwrite");
    const store = transaction.objectStore("pending_ops");
    for (const op of ops) {
      if (op.sync_status === "synced") store.delete(op.id);
    }
    transaction.oncomplete = () => { db.close(); resolve(); };
    transaction.onerror = () => { db.close(); reject(transaction.error); };
  });
}

export async function pendingCount(attemptId: string): Promise<number> {
  const ops = await listPendingOps(attemptId);
  return ops.filter((op) => op.sync_status !== "synced").length;
}

/* --------------------------------------------------------------- */
/* Workspace mirror (offline read-through cache)                    */
/* --------------------------------------------------------------- */

export async function cacheWorkspaceSnapshot(attemptId: string, snapshot: unknown): Promise<void> {
  const record: WorkspaceMirror = {
    attempt_id: attemptId,
    cached_at: new Date().toISOString(),
    snapshot,
  };
  await withStore("mirror", "readwrite", (store) => store.put(record));
}

export async function readWorkspaceSnapshot<T>(attemptId: string): Promise<{ cached_at: string; snapshot: T } | null> {
  const record = await withStore("mirror", "readonly", (store) => store.get(attemptId));
  if (!record) return null;
  return { cached_at: record.cached_at, snapshot: record.snapshot as T };
}
