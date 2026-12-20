import { describe, expect, it } from "vitest";
import {
  MeasurementError,
  correctedReading,
  micrometerLeastCount,
  micrometerObserved,
  roundToStep,
  summarizeReadings,
  toMm,
  vernierLeastCount,
  vernierObserved,
  zeroCorrection,
} from "./measurement";

describe("least counts", () => {
  it("computes vernier least count", () => {
    expect(vernierLeastCount(1, 50)).toBeCloseTo(0.02, 10);
    expect(vernierLeastCount(1, 10)).toBeCloseTo(0.1, 10);
  });

  it("computes micrometer least count", () => {
    expect(micrometerLeastCount(0.5, 50)).toBeCloseTo(0.01, 10);
    expect(micrometerLeastCount(0.5, 100)).toBeCloseTo(0.005, 10);
  });

  it("rejects invalid specifications", () => {
    expect(() => vernierLeastCount(0, 50)).toThrow(MeasurementError);
    expect(() => micrometerLeastCount(0.5, 0)).toThrow(MeasurementError);
  });
});

describe("vernier readings", () => {
  it("reads main scale plus coincidence", () => {
    expect(vernierObserved(24, 43)).toBeCloseTo(24.86, 10);
  });

  it("applies positive and negative zero error", () => {
    const observed = vernierObserved(24, 43);
    expect(correctedReading(observed, 0.04)).toBeCloseTo(24.82, 10);
    expect(correctedReading(observed, -0.04)).toBeCloseTo(24.9, 10);
  });

  it("has no floating point display artefacts", () => {
    expect(vernierObserved(0.3, 1, { vernierDivisions: 10 })).toBe(0.4);
  });

  it("rejects out-of-range divisions and negative main scale", () => {
    expect(() => vernierObserved(10, 50)).toThrow(MeasurementError);
    expect(() => vernierObserved(-1, 3)).toThrow(MeasurementError);
    expect(() => vernierObserved(10, 1.5)).toThrow(MeasurementError);
  });
});

describe("micrometer readings", () => {
  it("reads sleeve plus thimble", () => {
    expect(micrometerObserved(5.5, 32)).toBeCloseTo(5.82, 10);
  });

  it("applies positive and negative zero error", () => {
    const observed = micrometerObserved(5.5, 32);
    expect(correctedReading(observed, 0.02)).toBeCloseTo(5.8, 10);
    expect(correctedReading(observed, -0.02)).toBeCloseTo(5.84, 10);
  });

  it("rejects thimble index equal to division count", () => {
    expect(() => micrometerObserved(5, 50)).toThrow(MeasurementError);
  });
});

describe("helpers", () => {
  it("converts supported units only", () => {
    expect(toMm(2.4, "cm")).toBeCloseTo(24, 10);
    expect(() => toMm(1, "inch")).toThrow(MeasurementError);
  });

  it("negates zero error for the correction", () => {
    expect(zeroCorrection(0.04)).toBeCloseTo(-0.04, 10);
    expect(zeroCorrection(-0.04)).toBeCloseTo(0.04, 10);
  });

  it("rounds to the instrument step", () => {
    expect(roundToStep(24.859999, 0.02)).toBe(24.86);
  });
});

describe("repeated readings", () => {
  it("summarises mean and spread", () => {
    const summary = summarizeReadings([24.82, 24.84, 24.83], 0.02);
    expect(summary.count).toBe(3);
    expect(summary.meanMm).toBeCloseTo(24.83, 10);
    expect(summary.standardDeviationMm).toBeCloseTo(0.01, 10);
    expect(summary.standardErrorMm).toBeGreaterThan(0);
    expect(summary.combinedUncertaintyMm).toBeGreaterThan(0);
  });

  it("returns null spread for a single reading", () => {
    const summary = summarizeReadings([5.8], 0.01);
    expect(summary.standardDeviationMm).toBeNull();
    expect(summary.standardErrorMm).toBeNull();
  });

  it("requires at least one reading", () => {
    expect(() => summarizeReadings([], 0.01)).toThrow(MeasurementError);
  });
});
