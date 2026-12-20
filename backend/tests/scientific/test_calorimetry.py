"""Reference-case tests for the calorimetry scientific engine.

Expected values are worked by hand from the standard equations so the
engine is checked against known-good numbers, not against itself.
"""

from decimal import Decimal

import pytest

from app.scientific_engine.calorimetry import (
    CalorimetryError,
    compute_observation,
    heat_calorimeter,
    heat_reaction,
    heat_solution,
    limiting_reagent,
    molar_enthalpy_kj_mol,
    moles_from_concentration,
    prediction_error,
    summarize_molar_enthalpies,
    temperature_change,
)


# ---------------------------------------------------------------- #
# Reactant quantities and limiting reagent
# ---------------------------------------------------------------- #


def test_moles_from_concentration():
    # 1.0 mol/L x 50.0 mL = 0.050 mol.
    assert moles_from_concentration(1.0, 50.0) == Decimal("0.05")


def test_limiting_reagent_selects_smaller_amount():
    result = limiting_reagent(0.02, 0.05)
    assert result["limiting_reagent"] == "acid"
    assert result["moles_neutralized_mol"] == Decimal("0.02")


def test_limiting_reagent_detects_excess_base():
    result = limiting_reagent(0.05, 0.08)
    assert result["limiting_reagent"] == "acid"
    assert result["moles_neutralized_mol"] == Decimal("0.05")


def test_limiting_reagent_equal_amounts():
    result = limiting_reagent(0.05, 0.05)
    assert result["limiting_reagent"] == "equal"
    assert result["moles_neutralized_mol"] == Decimal("0.05")


@pytest.mark.parametrize(
    "call",
    [
        lambda: limiting_reagent(0, 0.05),
        lambda: limiting_reagent(0.05, 0),
        lambda: moles_from_concentration(0, 50),
        lambda: moles_from_concentration(1, 0),
    ],
)
def test_reactant_quantities_reject_invalid_input(call):
    with pytest.raises(CalorimetryError):
        call()


# ---------------------------------------------------------------- #
# Heat balance
# ---------------------------------------------------------------- #


def test_temperature_change_is_final_minus_initial():
    assert temperature_change(25.0, 31.0) == Decimal("6.0")


def test_temperature_change_rejects_below_absolute_zero():
    with pytest.raises(CalorimetryError):
        temperature_change(-300.0, 20.0)


def test_heat_solution_reference_case():
    # q = 100 g x 4.18 J/(g K) x 6 K = 2508 J.
    assert heat_solution(100.0, 4.18, 6.0) == Decimal("2508.00")


def test_heat_calorimeter_reference_case():
    # q_cal = 27.5 J/K x 6 K = 165 J.
    assert heat_calorimeter(27.5, 6.0) == Decimal("165.0")


def test_heat_calorimeter_zero_capacity_is_allowed():
    assert heat_calorimeter(0, 6.0) == Decimal("0")


def test_heat_reaction_is_negative_of_gained_heat():
    assert heat_reaction(2508.0, 165.0) == Decimal("-2673.00")


def test_molar_enthalpy_reference_case():
    # dH = -2673 J / 0.05 mol / 1000 = -53.46 kJ/mol.
    assert molar_enthalpy_kj_mol(-2673.0, 0.05) == Decimal("-53.46")


def test_molar_enthalpy_requires_positive_moles():
    with pytest.raises(CalorimetryError):
        molar_enthalpy_kj_mol(-2673.0, 0)


# ---------------------------------------------------------------- #
# Full observation
# ---------------------------------------------------------------- #


def test_compute_observation_reference_case():
    result = compute_observation(
        solution_mass_g=100,
        specific_heat_capacity_j_g_k=4.18,
        calorimeter_heat_capacity_j_k=27.5,
        acid_concentration_mol_l=1.0,
        acid_volume_ml=50.0,
        base_concentration_mol_l=1.0,
        base_volume_ml=50.0,
        initial_temperature_c=25.0,
        final_temperature_c=31.0,
    )

    assert result["delta_t_c"] == Decimal("6.0")
    assert result["moles_neutralized_mol"] == Decimal("0.05")
    assert result["limiting_reagent"] == "equal"
    assert result["q_solution_j"] == Decimal("2508.00")
    assert result["q_calorimeter_j"] == Decimal("165.0")
    assert result["q_reaction_j"] == Decimal("-2673.00")
    assert result["molar_enthalpy_kj_mol"] == Decimal("-53.46")
    assert result["heat_released_kj"] == Decimal("2.67300")
    assert result["assumptions"]


def test_compute_observation_uses_limiting_reagent():
    result = compute_observation(
        solution_mass_g=100,
        specific_heat_capacity_j_g_k=4.18,
        calorimeter_heat_capacity_j_k=0,
        acid_concentration_mol_l=1.0,
        acid_volume_ml=10.0,  # 0.01 mol acid
        base_concentration_mol_l=1.0,
        base_volume_ml=50.0,  # 0.05 mol base
        initial_temperature_c=25.0,
        final_temperature_c=25.5,
    )
    assert result["limiting_reagent"] == "acid"
    assert result["moles_neutralized_mol"] == Decimal("0.01")


# ---------------------------------------------------------------- #
# Summaries and prediction error
# ---------------------------------------------------------------- #


def test_summarize_single_value_has_no_spread():
    summary = summarize_molar_enthalpies([-53.46])
    assert summary["count"] == 1
    assert summary["mean_kj_mol"] == Decimal("-53.46")
    assert summary["standard_deviation_kj_mol"] is None


def test_summarize_multiple_values():
    summary = summarize_molar_enthalpies([-53.46, -54.0])
    assert summary["count"] == 2
    assert summary["mean_kj_mol"] == Decimal("-53.73")
    # Sample stdev of two values separated by 0.54 is 0.54/sqrt(2).
    assert float(summary["standard_deviation_kj_mol"]) == pytest.approx(
        0.38183766, abs=1e-6
    )
    assert float(summary["standard_error_kj_mol"]) == pytest.approx(
        0.27, abs=1e-6
    )


def test_summarize_requires_values():
    with pytest.raises(CalorimetryError):
        summarize_molar_enthalpies([])


def test_prediction_error_reference_case():
    error = prediction_error(-55.0, -53.46)
    assert error["absolute_error_kj_mol"] == Decimal("1.54")
    assert error["percentage_error_percent"] == Decimal("2.8")
