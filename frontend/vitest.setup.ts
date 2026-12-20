import { beforeEach } from "vitest";

// Expose fake IndexedDB to the global scope so that offline.ts can use it
// without modification.
import { indexedDB, IDBKeyRange } from "fake-indexeddb";

(globalThis as any).indexedDB = indexedDB;
(globalThis as any).IDBKeyRange = IDBKeyRange;

// Reset IndexedDB between tests to avoid state leakage.
beforeEach(async () => {
  // Delete all existing databases
  const dbNames = await indexedDB.databases();
  for (const db of dbNames) {
    if (db.name) {
      await indexedDB.deleteDatabase(db.name);
    }
  }
});
