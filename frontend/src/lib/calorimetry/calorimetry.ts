/**
 * Solution calorimetry calculations (strong acid / strong base).
 *
 * Mirrors the authoritative Python engine
 * (backend/app/scientific_engine/calorimetry) so the student UI and the
 * offline queue display the same numbers the server computes.
 *
 * Every value is an explicit input or a stated assumption:
 *   q_solution    = m_solution * c_solution * dT
 *   q_calorimeter = C_calorimeter * dT
 *   q_reaction    = -(q_solution + q_calorimeter)
 *   dH_molar      = q_reaction / n_neutralized
 */

export const ASSUMPTIONS = [
  "Strong monoprotic acid and strong base react 1:1 through H3O+ + OH- -> 2 H2O; the limiting reagent is fully neutralized.",
  "The solution mass and specific heat capacity are the values entered; no water density or heat capacity is assumed.",
  "The calorimeter heat capacity is the stated value; zero means it is treated as negligible.",
  "Constant pressure (open Dewar): the measured heat equals the enthalpy change; 1 °C change equals 1 K.",
  "The temperature change uses the corrected temperatures entered; heat leak is covered only by the calorimeter term.",
] as const;

export class CalorimetryError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "CalorimetryError";
  }
}

function assertFinite(value: unknown, field: string): number {
  if (typeof value !== "number" || !Number.isFinite(value)) {
    throw new CalorimetryError(`${field} must be a finite number.`);
  }
  return value;
}

function assertPositive(value: unknown, field: string): number {
  const number = assertFinite(value, field);
  if (number <= 0) throw new CalorimetryError(`${field} must be greater than zero.`);
  return number;
}

function assertNonNegative(value: unknown, field: string): number {
  const number = assertFinite(value, field);
  if (number < 0) throw new CalorimetryError(`${field} cannot be negative.`);
  return number;
}

function assertTemperature(value: unknown, field: string): number {
  const number = assertFinite(value, field);
  if (number <= -273.15) {
    throw new CalorimetryError(`${field} must be above absolute zero (-273.15 °C).`);
  }
  return number;
}

export interface CalorimetrySpecification {
  solutionMassG: number;
  specificHeatCapacityJgK: number;
  calorimeterHeatCapacityJK: number;
  acidConcentrationMolL: number;
  acidVolumeMl: number;
  baseConcentrationMolL: number;
  baseVolumeMl: number;
}

export interface LimitingReagentResult {
  acidMol: number;
  baseMol: number;
  limitingReagent: "acid" | "base" | "equal";
  molesNeutralizedMol: number;
}

export interface CalorimetryObservationResult {
  initialTemperatureC: number;
  finalTemperatureC: number;
  deltaTC: number;
  acidMol: number;
  baseMol: number;
  limitingReagent: "acid" | "base" | "equal";
  molesNeutralizedMol: number;
  qSolutionJ: number;
  qCalorimeterJ: number;
  qReactionJ: number;
  heatReleasedKj: number;
  molarEnthalpyKjMol: number;
}

export interface MolarEnthalpySummary {
  count: number;
  meanKjMol: number;
  standardDeviationKjMol: number | null;
  standardErrorKjMol: number | null;
}

/** n = c (mol/L) * V (mL) / 1000. */
export function molesFromConcentration(concentrationMolL: number, volumeMl: number): number {
  return (assertPositive(concentrationMolL, "concentrationMolL") * assertPositive(volumeMl, "volumeMl")) / 1000;
}

/** Limiting reagent for the 1:1 neutralization H3O+ + OH- -> 2 H2O. */
export function limitingReagent(acidMol: number, baseMol: number): LimitingReagentResult {
  const acid = assertNonNegative(acidMol, "acidMol");
  const base = assertNonNegative(baseMol, "baseMol");
  if (acid === 0 || base === 0) {
    throw new CalorimetryError("Both reactants must be present to neutralize.");
  }
  const limitingReagent = acid < base ? "acid" : base < acid ? "base" : "equal";
  return { acidMol: acid, baseMol: base, limitingReagent, molesNeutralizedMol: Math.min(acid, base) };
}

/** dT = T_final - T_initial, in K (identical to the °C difference). */
export function temperatureChange(initialTemperatureC: number, finalTemperatureC: number): number {
  return (
    assertTemperature(finalTemperatureC, "finalTemperatureC") -
    assertTemperature(initialTemperatureC, "initialTemperatureC")
  );
}

/** q_solution = m * c * dT, in joules. */
export function heatSolution(solutionMassG: number, specificHeatCapacityJgK: number, deltaTC: number): number {
  return (
    assertPositive(solutionMassG, "solutionMassG") *
    assertPositive(specificHeatCapacityJgK, "specificHeatCapacityJgK") *
    assertFinite(deltaTC, "deltaTC")
  );
}

/** q_calorimeter = C_cal * dT, in joules. */
export function heatCalorimeter(calorimeterHeatCapacityJK: number, deltaTC: number): number {
  return assertNonNegative(calorimeterHeatCapacityJK, "calorimeterHeatCapacityJK") * assertFinite(deltaTC, "deltaTC");
}

/** q_reaction = -(q_solution + q_calorimeter), in joules. */
export function heatReaction(qSolutionJ: number, qCalorimeterJ: number): number {
  return -(assertFinite(qSolutionJ, "qSolutionJ") + assertFinite(qCalorimeterJ, "qCalorimeterJ"));
}

/** dH = q_reaction (J) / n (mol) / 1000, in kJ/mol. */
export function molarEnthalpyKjMol(qReactionJ: number, molesNeutralizedMol: number): number {
  return assertFinite(qReactionJ, "qReactionJ") / 1000 / assertPositive(molesNeutralizedMol, "molesNeutralizedMol");
}

/** Full derived result for one preserved temperature observation. */
export function computeObservation(
  specification: CalorimetrySpecification,
  initialTemperatureC: number,
  finalTemperatureC: number,
): CalorimetryObservationResult {
  const acidMol = molesFromConcentration(specification.acidConcentrationMolL, specification.acidVolumeMl);
  const baseMol = molesFromConcentration(specification.baseConcentrationMolL, specification.baseVolumeMl);
  const reagent = limitingReagent(acidMol, baseMol);

  const initial = assertTemperature(initialTemperatureC, "initialTemperatureC");
  const final = assertTemperature(finalTemperatureC, "finalTemperatureC");
  const deltaTC = final - initial;

  const qSolutionJ = heatSolution(specification.solutionMassG, specification.specificHeatCapacityJgK, deltaTC);
  const qCalorimeterJ = heatCalorimeter(specification.calorimeterHeatCapacityJK, deltaTC);
  const qReactionJ = heatReaction(qSolutionJ, qCalorimeterJ);
  const molarEnthalpyKjMolValue = molarEnthalpyKjMol(qReactionJ, reagent.molesNeutralizedMol);

  return {
    initialTemperatureC: initial,
    finalTemperatureC: final,
    deltaTC,
    acidMol: reagent.acidMol,
    baseMol: reagent.baseMol,
    limitingReagent: reagent.limitingReagent,
    molesNeutralizedMol: reagent.molesNeutralizedMol,
    qSolutionJ,
    qCalorimeterJ,
    qReactionJ,
    heatReleasedKj: -qReactionJ / 1000,
    molarEnthalpyKjMol: molarEnthalpyKjMolValue,
  };
}

/** Mean, sample standard deviation and standard error of dH values. */
export function summarizeMolarEnthalpies(values: number[]): MolarEnthalpySummary {
  if (values.length === 0) throw new CalorimetryError("At least one molar enthalpy value is required.");
  const numbers = values.map((value) => assertFinite(value, "molarEnthalpyKjMol"));
  const n = numbers.length;
  const meanKjMol = numbers.reduce((a, b) => a + b, 0) / n;
  if (n < 2) {
    return { count: n, meanKjMol, standardDeviationKjMol: null, standardErrorKjMol: null };
  }
  const variance = numbers.reduce((acc, value) => acc + (value - meanKjMol) ** 2, 0) / (n - 1);
  const standardDeviationKjMol = Math.sqrt(variance);
  return {
    count: n,
    meanKjMol,
    standardDeviationKjMol,
    standardErrorKjMol: standardDeviationKjMol / Math.sqrt(n),
  };
}

/** Absolute and percentage error of a committed prediction. */
export function predictionError(
  predictedMolarEnthalpyKjMol: number,
  measuredMolarEnthalpyKjMol: number,
): { absoluteErrorKjMol: number; percentageErrorPercent: number | null } {
  const predicted = assertFinite(predictedMolarEnthalpyKjMol, "predictedMolarEnthalpyKjMol");
  const measured = assertFinite(measuredMolarEnthalpyKjMol, "measuredMolarEnthalpyKjMol");
  const absoluteErrorKjMol = Math.abs(measured - predicted);
  return {
    absoluteErrorKjMol,
    percentageErrorPercent: predicted !== 0 ? (absoluteErrorKjMol / Math.abs(predicted)) * 100 : null,
  };
}
