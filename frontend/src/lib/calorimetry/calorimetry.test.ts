import { describe, expect, it } from "vitest";
import {
  CalorimetryError,
  computeObservation,
  heatCalorimeter,
  heatReaction,
  heatSolution,
  limitingReagent,
  molarEnthalpyKjMol,
  molesFromConcentration,
  predictionError,
  summarizeMolarEnthalpies,
  temperatureChange,
} from "./calorimetry";

const SPECIFICATION = {
  solutionMassG: 100,
  specificHeatCapacityJgK: 4.18,
  calorimeterHeatCapacityJK: 27.5,
  acidConcentrationMolL: 1,
  acidVolumeMl: 50,
  baseConcentrationMolL: 1,
  baseVolumeMl: 50,
};

describe("reactant quantities", () => {
  it("computes moles from concentration and volume", () => {
    expect(molesFromConcentration(1, 50)).toBeCloseTo(0.05, 12);
  });

  it("selects the limiting reagent", () => {
    expect(limitingReagent(0.02, 0.05)).toEqual({
      acidMol: 0.02,
      baseMol: 0.05,
      limitingReagent: "acid",
      molesNeutralizedMol: 0.02,
    });
    expect(limitingReagent(0.05, 0.05).limitingReagent).toBe("equal");
  });

  it("rejects invalid reactant amounts", () => {
    expect(() => limitingReagent(0, 0.05)).toThrow(CalorimetryError);
    expect(() => molesFromConcentration(0, 50)).toThrow(CalorimetryError);
  });
});

describe("heat balance", () => {
  it("computes the temperature change", () => {
    expect(temperatureChange(25, 31)).toBeCloseTo(6, 12);
  });

  it("rejects temperatures below absolute zero", () => {
    expect(() => temperatureChange(-300, 20)).toThrow(CalorimetryError);
  });

  it("matches the hand-worked reference case", () => {
    // q_solution = 100 x 4.18 x 6 = 2508 J
    expect(heatSolution(100, 4.18, 6)).toBeCloseTo(2508, 9);
    // q_calorimeter = 27.5 x 6 = 165 J
    expect(heatCalorimeter(27.5, 6)).toBeCloseTo(165, 9);
    // q_reaction = -(2508 + 165) = -2673 J
    expect(heatReaction(2508, 165)).toBeCloseTo(-2673, 9);
    // dH = -2673 / 0.05 / 1000 = -53.46 kJ/mol
    expect(molarEnthalpyKjMol(-2673, 0.05)).toBeCloseTo(-53.46, 9);
  });

  it("requires positive moles for a molar enthalpy", () => {
    expect(() => molarEnthalpyKjMol(-2673, 0)).toThrow(CalorimetryError);
  });
});

describe("full observation", () => {
  it("derives every quantity from the raw temperatures", () => {
    const result = computeObservation(SPECIFICATION, 25, 31);
    expect(result.deltaTC).toBeCloseTo(6, 12);
    expect(result.molesNeutralizedMol).toBeCloseTo(0.05, 12);
    expect(result.qSolutionJ).toBeCloseTo(2508, 9);
    expect(result.qCalorimeterJ).toBeCloseTo(165, 9);
    expect(result.qReactionJ).toBeCloseTo(-2673, 9);
    expect(result.heatReleasedKj).toBeCloseTo(2.673, 9);
    expect(result.molarEnthalpyKjMol).toBeCloseTo(-53.46, 9);
  });

  it("uses the limiting reagent for the molar enthalpy", () => {
    const result = computeObservation(
      { ...SPECIFICATION, acidVolumeMl: 10 },
      25,
      25.5,
    );
    expect(result.limitingReagent).toBe("acid");
    expect(result.molesNeutralizedMol).toBeCloseTo(0.01, 12);
  });
});

describe("summaries and prediction error", () => {
  it("summarizes repeated enthalpies", () => {
    const summary = summarizeMolarEnthalpies([-53.46, -54]);
    expect(summary.count).toBe(2);
    expect(summary.meanKjMol).toBeCloseTo(-53.73, 9);
    expect(summary.standardDeviationKjMol).toBeCloseTo(0.38183766, 6);
    expect(summary.standardErrorKjMol).toBeCloseTo(0.27, 6);
  });

  it("returns no spread for a single value", () => {
    const summary = summarizeMolarEnthalpies([-53.46]);
    expect(summary.standardDeviationKjMol).toBeNull();
  });

  it("computes prediction error", () => {
    const error = predictionError(-55, -53.46);
    expect(error.absoluteErrorKjMol).toBeCloseTo(1.54, 12);
    expect(error.percentageErrorPercent).toBeCloseTo(2.8, 12);
  });
});
