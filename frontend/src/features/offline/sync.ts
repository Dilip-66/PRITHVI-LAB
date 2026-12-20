/**
 * Flush pending workspace operations to the server, oldest first.
 *
 * Replay is safe: prediction and explanation are idempotent PUTs;
 * trials replay with the client-chosen trial number and the server
 * returns 409 for duplicates, which we treat as acknowledged.
 */

import {
  addCalorimetryObservationAuthed,
  addMeasurementReadingAuthed,
  addTrialAuthed,
  ApiError,
  runBisectionAuthed,
  saveBisectionPredictionAuthed,
  saveCalorimetryPredictionAuthed,
  saveExplanationAuthed,
  saveMeasurementPredictionAuthed,
  savePredictionAuthed,
  updateCalorimetryConfigurationAuthed,
  updateMeasurementConfigurationAuthed,
} from "@/lib/api";
import {
  deleteSyncedOps,
  listPendingOps,
  markOpStatus,
  type PendingOp,
  type PredictionPayload,
  type TrialPayload,
  type ExplanationPayload,
  type CalorimetryConfigurationPayload,
  type CalorimetryObservationPayload,
  type CalorimetryPredictionPayload,
  type BisectionPredictionPayload,
  type BisectionRunPayload,
  type MeasurementConfigurationPayload,
  type MeasurementPredictionPayload,
  type MeasurementReadingPayload,
} from "./offline";

export interface FlushResult {
  synced: number;
  failed: number;
  remaining: number;
}

export async function flushOne(op: PendingOp, token: string, attemptId: string): Promise<"synced" | "failed"> {
  try {
    if (op.entity_type === "prediction") {
      const payload = op.payload as PredictionPayload;
      await savePredictionAuthed(attemptId, payload, token);
      return "synced";
    }

    if (op.entity_type === "trial") {
      const payload = op.payload as TrialPayload;
      try {
        await addTrialAuthed(
          attemptId,
          {
            oscillations_count: payload.oscillations_count,
            measured_time_s: payload.measured_time_s,
            trial_number: payload.trial_number,
            observation_note: payload.observation_note ?? null,
          },
          token,
        );
      } catch (error) {
        // A duplicate trial number means a previous flush landed it.
        if (error instanceof ApiError && error.status === 409) {
          return "synced";
        }
        throw error;
      }
      return "synced";
    }

    if (op.entity_type === "explanation") {
      const payload = op.payload as ExplanationPayload;
      await saveExplanationAuthed(attemptId, payload.explanation, token);
      return "synced";
    }

    if (op.entity_type === "measurement_reading") {
      const payload = op.payload as MeasurementReadingPayload;
      try {
        await addMeasurementReadingAuthed(
          attemptId,
          {
            main_scale_reading_mm: payload.main_scale_reading_mm,
            scale_division: payload.scale_division,
            trial_number: payload.trial_number,
            note: payload.note ?? null,
          },
          token,
        );
      } catch (error) {
        // A duplicate trial number means a previous flush landed it.
        if (error instanceof ApiError && error.status === 409) {
          return "synced";
        }
        throw error;
      }
      return "synced";
    }

    if (op.entity_type === "measurement_prediction") {
      const payload = op.payload as MeasurementPredictionPayload;
      await saveMeasurementPredictionAuthed(attemptId, payload, token);
      return "synced";
    }

    if (op.entity_type === "measurement_configuration") {
      const payload = op.payload as MeasurementConfigurationPayload;
      await updateMeasurementConfigurationAuthed(attemptId, payload, token);
      return "synced";
    }

    if (op.entity_type === "calorimetry_observation") {
      const payload = op.payload as CalorimetryObservationPayload;
      try {
        await addCalorimetryObservationAuthed(
          attemptId,
          {
            initial_temperature_c: payload.initial_temperature_c,
            final_temperature_c: payload.final_temperature_c,
            trial_number: payload.trial_number,
            note: payload.note ?? null,
          },
          token,
        );
      } catch (error) {
        // A duplicate trial number means a previous flush landed it.
        if (error instanceof ApiError && error.status === 409) {
          return "synced";
        }
        throw error;
      }
      return "synced";
    }

    if (op.entity_type === "calorimetry_prediction") {
      const payload = op.payload as CalorimetryPredictionPayload;
      await saveCalorimetryPredictionAuthed(attemptId, payload, token);
      return "synced";
    }

    if (op.entity_type === "calorimetry_configuration") {
      const payload = op.payload as CalorimetryConfigurationPayload;
      await updateCalorimetryConfigurationAuthed(attemptId, payload, token);
      return "synced";
    }

    if (op.entity_type === "bisection_prediction") {
      const payload = op.payload as BisectionPredictionPayload;
      await saveBisectionPredictionAuthed(attemptId, payload, token);
      return "synced";
    }

    if (op.entity_type === "bisection_run") {
      const payload = op.payload as BisectionRunPayload;
      await runBisectionAuthed(attemptId, payload, token);
      return "synced";
    }

    return "synced";
  } catch (error) {
    const message = error instanceof Error ? error.message : "Sync failed.";
    await markOpStatus(op.id, "failed", message);
    return "failed";
  }
}

export async function flushPendingOps(
  attemptId: string,
  token: string,
  actorId?: string,
): Promise<FlushResult> {
  const ops = await listPendingOps(attemptId, actorId);
  let synced = 0;
  let failed = 0;

  for (const op of ops) {
    if (op.sync_status === "synced") {
      synced += 1;
      continue;
    }

    await markOpStatus(op.id, "syncing");
    // Abort the flush on transient failure so order is preserved and
    // pending work is never skipped ahead of a failed operation.
    const outcome = await flushOne(op, token, attemptId);
    if (outcome === "synced") {
      await markOpStatus(op.id, "synced");
      synced += 1;
    } else {
      failed += 1;
      break;
    }
  }

  await deleteSyncedOps(attemptId);
  const remaining = (await listPendingOps(attemptId, actorId)).filter(
    (op) => op.sync_status !== "synced",
  ).length;

  return { synced, failed, remaining };
}
