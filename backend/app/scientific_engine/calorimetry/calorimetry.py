"""Scientific calculations for solution calorimetry investigations.

The engine works with the strong acid / strong base neutralization already
implemented by the public chemistry lab:

    H3O+(aq) + OH-(aq) -> 2 H2O(l)

Every quantity used by the calculation is an explicit input or a stated
assumption. In particular:

- the mass of the mixed solution is entered, never derived from an
  assumed water density;
- the solution specific heat capacity and the calorimeter heat capacity
  are entered, never assumed;
- the reactant concentrations and volumes are entered, so the limiting
  reagent is derived from the stated stoichiometry (1:1).

Heat balance at constant pressure (the Dewar is open to the atmosphere):

    q_solution   = m_solution * c_solution * dT
    q_calorimeter = C_calorimeter * dT
    q_reaction   = -(q_solution + q_calorimeter)
    dH_molar     = q_reaction / n_neutralized

``dT`` is the corrected/adiabatic temperature rise, in kelvin or degrees
Celsius (the two differ only by an offset, so a difference is identical).
A positive ``dT`` gives a negative ``q_reaction`` for an exothermic
neutralization.

All arithmetic uses :class:`~decimal.Decimal` so stored and displayed
values never pick up binary floating-point artefacts.
"""

from decimal import Decimal, ROUND_HALF_UP

__all__ = [
    "ASSUMPTIONS",
    "CalorimetryError",
    "to_decimal",
    "moles_from_concentration",
    "limiting_reagent",
    "temperature_change",
    "heat_solution",
    "heat_calorimeter",
    "heat_reaction",
    "molar_enthalpy_kj_mol",
    "compute_observation",
    "summarize_molar_enthalpies",
    "prediction_error",
]

ABSOLUTE_ZERO_C = Decimal("-273.15")

ASSUMPTIONS: tuple[str, ...] = (
    "Strong monoprotic acid and strong base react 1:1 through "
    "H3O+ + OH- -> 2 H2O; the limiting reagent is fully neutralized.",
    "The solution mass and specific heat capacity are the values entered "
    "for the mixed solution; no water density or heat capacity is assumed.",
    "The calorimeter heat capacity is the stated value; zero means the "
    "calorimeter's own heat capacity is treated as negligible.",
    "Constant pressure (the Dewar is open), so the measured heat equals "
    "the enthalpy change; 1 °C of temperature change equals 1 K.",
    "The temperature change uses the corrected/adiabatic temperatures "
    "entered by the investigator; heat leak to the surroundings is "
    "accounted for only through the calorimeter term.",
)


class CalorimetryError(ValueError):
    """A physically inconsistent or invalid calorimetry input."""


def to_decimal(value: object, field: str = "value") -> Decimal:
    """Convert a number to an exact Decimal, rejecting bools and NaN/inf."""
    if isinstance(value, bool) or not isinstance(
        value, (int, float, str, Decimal)
    ):
        raise CalorimetryError(f"{field} must be a number.")
    try:
        result = Decimal(str(value))
    except Exception as exc:  # noqa: BLE001 - normalise to our error type
        raise CalorimetryError(f"{field} must be a valid number.") from exc
    if not result.is_finite():
        raise CalorimetryError(f"{field} must be a finite number.")
    return result


def _positive(value: object, field: str) -> Decimal:
    number = to_decimal(value, field)
    if number <= 0:
        raise CalorimetryError(f"{field} must be greater than zero.")
    return number


def _non_negative(value: object, field: str) -> Decimal:
    number = to_decimal(value, field)
    if number < 0:
        raise CalorimetryError(f"{field} cannot be negative.")
    return number


def _temperature(value: object, field: str) -> Decimal:
    number = to_decimal(value, field)
    if number <= ABSOLUTE_ZERO_C:
        raise CalorimetryError(
            f"{field} must be above absolute zero (-273.15 °C)."
        )
    return number


def moles_from_concentration(
    concentration_mol_l: object,
    volume_ml: object,
) -> Decimal:
    """n = c (mol/L) x V (mL) / 1000."""
    concentration = _positive(concentration_mol_l, "concentration_mol_l")
    volume = _positive(volume_ml, "volume_ml")
    return concentration * volume / Decimal(1000)


def limiting_reagent(acid_mol: object, base_mol: object) -> dict:
    """Limiting reagent for a 1:1 neutralization.

    Returns the stated reactant amounts, which reagent limits the
    reaction ("acid", "base" or "equal") and the moles neutralized.
    """
    acid = _non_negative(acid_mol, "acid_mol")
    base = _non_negative(base_mol, "base_mol")
    if acid == 0 or base == 0:
        raise CalorimetryError(
            "Both reactants must be present to neutralize."
        )

    if acid < base:
        limiting = "acid"
    elif base < acid:
        limiting = "base"
    else:
        limiting = "equal"

    return {
        "acid_mol": acid,
        "base_mol": base,
        "limiting_reagent": limiting,
        "moles_neutralized_mol": min(acid, base),
    }


def temperature_change(
    initial_temperature_c: object,
    final_temperature_c: object,
) -> Decimal:
    """dT = T_final - T_initial (K, identical to °C difference)."""
    initial = _temperature(initial_temperature_c, "initial_temperature_c")
    final = _temperature(final_temperature_c, "final_temperature_c")
    return final - initial


def heat_solution(
    solution_mass_g: object,
    specific_heat_capacity_j_g_k: object,
    delta_t_c: object,
) -> Decimal:
    """q_solution = m * c * dT, in joules."""
    mass = _positive(solution_mass_g, "solution_mass_g")
    capacity = _positive(
        specific_heat_capacity_j_g_k, "specific_heat_capacity_j_g_k"
    )
    delta_t = to_decimal(delta_t_c, "delta_t_c")
    return mass * capacity * delta_t


def heat_calorimeter(
    calorimeter_heat_capacity_j_k: object,
    delta_t_c: object,
) -> Decimal:
    """q_calorimeter = C_cal * dT, in joules."""
    capacity = _non_negative(
        calorimeter_heat_capacity_j_k, "calorimeter_heat_capacity_j_k"
    )
    delta_t = to_decimal(delta_t_c, "delta_t_c")
    return capacity * delta_t


def heat_reaction(
    q_solution_j: object,
    q_calorimeter_j: object,
) -> Decimal:
    """q_reaction = -(q_solution + q_calorimeter), in joules.

    Negative for an exothermic reaction (the solution and calorimeter
    gained the heat the reaction released).
    """
    solution = to_decimal(q_solution_j, "q_solution_j")
    calorimeter = to_decimal(q_calorimeter_j, "q_calorimeter_j")
    return -(solution + calorimeter)


def molar_enthalpy_kj_mol(
    q_reaction_j: object,
    moles_neutralized_mol: object,
) -> Decimal:
    """dH = q_reaction (J) / n (mol) / 1000, in kJ/mol."""
    heat = to_decimal(q_reaction_j, "q_reaction_j")
    moles = _positive(moles_neutralized_mol, "moles_neutralized_mol")
    return heat / Decimal(1000) / moles


def compute_observation(
    *,
    solution_mass_g: object,
    specific_heat_capacity_j_g_k: object,
    calorimeter_heat_capacity_j_k: object,
    acid_concentration_mol_l: object,
    acid_volume_ml: object,
    base_concentration_mol_l: object,
    base_volume_ml: object,
    initial_temperature_c: object,
    final_temperature_c: object,
) -> dict:
    """Full derived result for one preserved temperature observation.

    Raw temperatures are the only measured inputs; every returned
    quantity is derived here so the UI, API and storage agree.
    """
    acid = moles_from_concentration(acid_concentration_mol_l, acid_volume_ml)
    base = moles_from_concentration(base_concentration_mol_l, base_volume_ml)
    reagent = limiting_reagent(acid, base)

    delta_t = temperature_change(
        initial_temperature_c, final_temperature_c
    )
    q_solution = heat_solution(
        solution_mass_g, specific_heat_capacity_j_g_k, delta_t
    )
    q_calorimeter = heat_calorimeter(
        calorimeter_heat_capacity_j_k, delta_t
    )
    q_reaction = heat_reaction(q_solution, q_calorimeter)
    molar_enthalpy = molar_enthalpy_kj_mol(
        q_reaction, reagent["moles_neutralized_mol"]
    )

    return {
        "initial_temperature_c": _temperature(
            initial_temperature_c, "initial_temperature_c"
        ),
        "final_temperature_c": _temperature(
            final_temperature_c, "final_temperature_c"
        ),
        "delta_t_c": delta_t,
        "acid_mol": reagent["acid_mol"],
        "base_mol": reagent["base_mol"],
        "limiting_reagent": reagent["limiting_reagent"],
        "moles_neutralized_mol": reagent["moles_neutralized_mol"],
        "q_solution_j": q_solution,
        "q_calorimeter_j": q_calorimeter,
        "q_reaction_j": q_reaction,
        "heat_released_kj": -q_reaction / Decimal(1000),
        "molar_enthalpy_kj_mol": molar_enthalpy,
        "assumptions": ASSUMPTIONS,
    }


def summarize_molar_enthalpies(values: list[object]) -> dict:
    """Mean, sample standard deviation and standard error of dH values."""
    if not values:
        raise CalorimetryError(
            "At least one molar enthalpy value is required."
        )
    numbers = [to_decimal(v, "molar_enthalpy_kj_mol") for v in values]
    n = len(numbers)
    mean_value = sum(numbers) / Decimal(n)
    if n < 2:
        return {
            "count": n,
            "mean_kj_mol": mean_value,
            "standard_deviation_kj_mol": None,
            "standard_error_kj_mol": None,
        }
    variance = sum((v - mean_value) ** 2 for v in numbers) / Decimal(n - 1)
    stdev = variance.sqrt()
    sem = stdev / Decimal(n).sqrt()
    return {
        "count": n,
        "mean_kj_mol": mean_value,
        "standard_deviation_kj_mol": stdev,
        "standard_error_kj_mol": sem,
    }


def prediction_error(
    predicted_molar_enthalpy_kj_mol: object,
    measured_molar_enthalpy_kj_mol: object,
) -> dict:
    """Absolute and percentage error of a committed prediction."""
    predicted = to_decimal(
        predicted_molar_enthalpy_kj_mol,
        "predicted_molar_enthalpy_kj_mol",
    )
    measured = to_decimal(
        measured_molar_enthalpy_kj_mol,
        "measured_molar_enthalpy_kj_mol",
    )
    absolute = abs(measured - predicted)
    percentage = (
        (absolute / abs(predicted)) * Decimal(100)
        if predicted != 0
        else None
    )
    return {
        "absolute_error_kj_mol": absolute,
        "percentage_error_percent": percentage,
    }


def quantize(value: Decimal, step: Decimal) -> Decimal:
    """Round to the nearest multiple of ``step`` (half up)."""
    if step <= 0:
        raise CalorimetryError("step must be positive.")
    return (
        value / step
    ).quantize(Decimal("1"), rounding=ROUND_HALF_UP) * step
