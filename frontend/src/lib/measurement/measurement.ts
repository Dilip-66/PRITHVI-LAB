/**
 * Precision measurement calculations (Vernier caliper & micrometer).
 *
 * Mirrors the authoritative Python engine
 * (backend/app/scientific_engine/measurement) so the student UI and the
 * offline queue can display the same numbers the server will compute.
 *
 * Zero-error convention: `zeroError` is what the instrument reads when
 * fully closed. `zeroCorrection = -zeroError` and
 * `corrected = observed - zeroError`.
 */

export type InstrumentKind = "vernier_caliper" | "micrometer";

export const SUPPORTED_UNITS = ["mm", "cm"] as const;
export type LengthUnit = (typeof SUPPORTED_UNITS)[number];

const UNIT_TO_MM: Record<LengthUnit, number> = { mm: 1, cm: 10 };

export class MeasurementError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "MeasurementError";
  }
}

function assertFinite(value: unknown, field: string): number {
  if (typeof value !== "number" || !Number.isFinite(value)) {
    throw new MeasurementError(`${field} must be a finite number.`);
  }
  return value;
}

export function toMm(value: number, unit: string): number {
  if (!(SUPPORTED_UNITS as readonly string[]).includes(unit)) {
    throw new MeasurementError(`Unsupported unit '${unit}'. Use mm or cm.`);
  }
  return assertFinite(value, "value") * UNIT_TO_MM[unit as LengthUnit];
}

/** Number of decimal places needed to represent a scale step exactly. */
export function decimalsOf(step: number): number {
  const text = String(step);
  if (text.includes("e-")) return Number(text.split("e-")[1]);
  const fraction = text.split(".")[1];
  return fraction ? fraction.length : 0;
}

/** Round to the nearest multiple of `step` (the instrument resolution). */
export function roundToStep(value: number, step: number): number {
  if (!(step > 0)) throw new MeasurementError("step must be positive.");
  const decimals = decimalsOf(step);
  const rounded = Math.round(value / step) * step;
  return Number(rounded.toFixed(decimals));
}

export function vernierLeastCount(mainScaleDivisionMm: number, vernierDivisions: number): number {
  assertFinite(mainScaleDivisionMm, "mainScaleDivisionMm");
  if (mainScaleDivisionMm <= 0) throw new MeasurementError("mainScaleDivisionMm must be positive.");
  if (!Number.isInteger(vernierDivisions) || vernierDivisions <= 0) {
    throw new MeasurementError("vernierDivisions must be a positive whole number.");
  }
  return mainScaleDivisionMm / vernierDivisions;
}

export function micrometerLeastCount(pitchMm: number, thimbleDivisions: number): number {
  assertFinite(pitchMm, "pitchMm");
  if (pitchMm <= 0) throw new MeasurementError("pitchMm must be positive.");
  if (!Number.isInteger(thimbleDivisions) || thimbleDivisions <= 0) {
    throw new MeasurementError("thimbleDivisions must be a positive whole number.");
  }
  return pitchMm / thimbleDivisions;
}

function assertDivision(division: number, divisions: number, name: string): number {
  if (!Number.isInteger(division) || division < 0 || division > divisions - 1) {
    throw new MeasurementError(`${name} must be between 0 and ${divisions - 1}.`);
  }
  return division;
}

export function vernierObserved(
  mainScaleReadingMm: number,
  coincidingDivision: number,
  options: { mainScaleDivisionMm?: number; vernierDivisions?: number } = {},
): number {
  const { mainScaleDivisionMm = 1, vernierDivisions = 50 } = options;
  const main = assertFinite(mainScaleReadingMm, "mainScaleReadingMm");
  if (main < 0) throw new MeasurementError("mainScaleReadingMm cannot be negative.");
  const lc = vernierLeastCount(mainScaleDivisionMm, vernierDivisions);
  assertDivision(coincidingDivision, vernierDivisions, "coincidingDivision");
  return roundToStep(main + coincidingDivision * lc, lc);
}

export function micrometerObserved(
  sleeveReadingMm: number,
  thimbleDivision: number,
  options: { pitchMm?: number; thimbleDivisions?: number } = {},
): number {
  const { pitchMm = 0.5, thimbleDivisions = 50 } = options;
  const sleeve = assertFinite(sleeveReadingMm, "sleeveReadingMm");
  if (sleeve < 0) throw new MeasurementError("sleeveReadingMm cannot be negative.");
  const lc = micrometerLeastCount(pitchMm, thimbleDivisions);
  assertDivision(thimbleDivision, thimbleDivisions, "thimbleDivision");
  return roundToStep(sleeve + thimbleDivision * lc, lc);
}

export function zeroCorrection(zeroErrorMm: number): number {
  return -assertFinite(zeroErrorMm, "zeroErrorMm");
}

export function correctedReading(observedMm: number, zeroErrorMm: number): number {
  const observed = assertFinite(observedMm, "observedMm");
  return roundToStep(observed + zeroCorrection(zeroErrorMm), 0.001);
}

export interface ReadingSummary {
  count: number;
  meanMm: number;
  standardDeviationMm: number | null;
  standardErrorMm: number | null;
  resolutionMm: number;
  combinedUncertaintyMm: number | null;
}

export function summarizeReadings(correctedReadings: number[], resolutionMm: number): ReadingSummary {
  if (correctedReadings.length === 0) {
    throw new MeasurementError("At least one corrected reading is required.");
  }
  const values = correctedReadings.map((v) => assertFinite(v, "correctedReading"));
  const n = values.length;
  const mean = values.reduce((a, b) => a + b, 0) / n;

  if (n < 2) {
    return {
      count: n,
      meanMm: mean,
      standardDeviationMm: null,
      standardErrorMm: null,
      resolutionMm,
      combinedUncertaintyMm: null,
    };
  }

  const variance = values.reduce((acc, v) => acc + (v - mean) ** 2, 0) / (n - 1);
  const stdev = Math.sqrt(variance);
  const sem = stdev / Math.sqrt(n);
  const typeB = resolutionMm / Math.sqrt(12);
  const combined = Math.sqrt(sem * sem + typeB * typeB);

  return {
    count: n,
    meanMm: mean,
    standardDeviationMm: stdev,
    standardErrorMm: sem,
    resolutionMm,
    combinedUncertaintyMm: combined,
  };
}
