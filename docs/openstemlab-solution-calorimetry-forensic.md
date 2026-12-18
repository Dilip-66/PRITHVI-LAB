# Open STEM Lab — Enthalpy of Neutralization (Solution Calorimetry): Forensic Inspection Report

**Reference:** https://www.openstemlab.org/chemistry/solution-calorimetry-neutralization/ (+ `/theory/`, `/report/`)
**Method:** Headless Chromium (Playwright) — live DOM, computed styles, interaction testing.
**Date:** 2026-11-18

## 1. Page inventory (top → bottom)

| # | Section | Content |
|---|---------|---------|
| 1 | Lesson sidebar | "openSTEMlab." / `Learn by measuring. Understand by reacting.` tagline / ← Chemistry labs / `LABORATORY 11` / nav (Explore, Understand the theory, Know your tools, Follow the method, Analyse your results, Check your understanding, Sample lab report, Search all experiments) / ← All subjects |
| 2 | Breadcrumb bar | `Chemistry / Enthalpy of Neutralization` · `FREE TO EXPLORE` |
| 3 | Hero | Kicker `LABORATORY 11 · NATURAL SCIENCES` · H1 "Determination of the Enthalpy of Acid-Base Neutralization via Solution Calorimetry" · sub-copy · chips: Workbench / Detailed theory / Method / My results / Example report |
| 4 | Workbench | H2 "Your virtual chemistry laboratory." + orange "Reset apparatus". Dark panel (same design system as pendulum/vernier reference) with 3 tabs: 🌡️ 1. Constant-Pressure Solution Calorimeter / 📊 2. Strong Acid vs Weak Acid vs Bomb vs Titration / 🔥 3. Adiabatic Cooling Extrapolation & Heat Loss Audit. Caption: "Mass observations are determined by the high-precision thermodynamic equation of state for pure liquid water…" |
| 5 | Apparatus | H2 "Analytical chemistry apparatus & tools." + 6 cards (Vacuum-Insulated Dewar Reaction Calorimeter / Calibrated NIST Four-Wire Platinum RTD Sensor / Motorized Variable-Speed PTFE Paddle Stirrer / Class A Volumetric Pipettes & Burettes / Thermostated Reagent Equilibration Bath / Electric Calibration Heater & Precision Coulometer) |
| 6 | Method | 6 steps: (01) Calorimeter Constant (Water Equivalent) Determination (02) Stock Solution Preparation & Thermal Equilibration (03) Calorimeter Charging (04) Pre-Period Baseline Recording (05) Rapid Neutralization Injection & Post-Period Monitoring (06) Adiabatic Extrapolation & Multi-Point Series — each with a collapsible "Why this step matters" |
| 7 | Notebook | `YOUR NOTEBOOK · N OBSERVATIONS` · H2 "Turn measurements into quantitative chemical insight." · chart card (ΔT vs n scatter, axis titles `Moles of water formed n (mol)` / `Corrected temperature rise ΔT (°C)`) · `ORDINARY LEAST-SQUARES FIT · m = ρ·V + m₀` — formula `ΔT = [|ΔH_neut| / C_eff] · n + ΔT₀ ==> ΔT = 125.87 · n` · observations table (duplicated columns in reference; our build uses 3) · `↓ Export CSV` / `Clear notebook` · H3 "Calculate it yourself." with ΔH_neut estimate input + "Check calculation" |
| 8 | Check your understanding | 4 MCQs with inline feedback (strong-acid/strong-base invariance, weak-acid ionization, Regnault-Pfaundler extrapolation, worked example −55.84 kJ/mol) |
| 9 | Footer | openstemlab. · All chemistry labs · Physical chemistry metrological model |

**Companion pages:** `/theory/` — H1 "Enthalpy of neutralization theory"; `/report/` — worked example with simulated series, graph, regression (verified our build reproduces the numbers exactly: ΔH = −55.84 kJ/mol, gradient 125.87 °C/mol, R² = 1.00000).

## 2. Design system (same family as pendulum/vernier references)

All colours/font/geometry measured via computed styles: `--paper #f7f6f0`, `--ink #23392f`, `--muted #748078`, `--line #dde1d7`, `--orange #bc4d2d`, `--cream #eeeee4`, `--green #285848`, workbench panel `≈#1f332b`, selected tab `rgb(41,70,58)`. Fonts: DM Sans (body) + Manrope (display). H1 52px Manrope 700. Panel radius 8px; buttons 5px radius.

## 3. Workbench behaviour (verified)

- **Hydronium-hydroxide moles slider** 0.02–0.07 mol (default 0.04), synced number input.
- **Neutralize, stir & record temperature rise** — drives the Dewar reacting animation; status → "Analytical balance stabilized: 5.035 g net mass." (their copy; ours: adiabatic-rise readout)
- **Record observation** — appends row; notebook count increments; ΔT shown to 0.001 °C.
- **Regression result** verified on 6 recorded points: gradient 125.87 °C/mol, intercept ~0, R² = 1.00000, ΔH = −55.85 kJ/mol (reference: −55.84, CIPM).

## 4. Data model

Ideal adiabatic solution calorimetry:
- `C_eff = m_soln·c_p + C_cal` (default 443.65 J/K)
- `ΔT = n · |ΔH| / C_eff` — observed: 0.020→2.517 °C, 0.030→3.778 °C, 0.040→5.035 °C, 0.050→6.293 °C, 0.060→7.551 °C, 0.070→8.811 °C
- `ΔH = −C_eff · d(ΔT)/d(n)` — LS gradient 125.8743 → −55.84 kJ/mol ✓

## 5. Assets & licensing

Not reused. Original SVG apparatus; fonts via Google Fonts CDN.

## 6. PRITHVI LAB implementation mapping

| Reference element | PRITHVI LAB equivalent |
|---|---|
| Lesson sidebar nav | PRITHVI LAB top bar + kicker chips (Workbench / Apparatus / Method / Notebook / Check yourself) |
| Tab 1: Solution calorimeter (SVG Dewar + thermistor + thermogram curve) | `CalorimetryLab.tsx` — original SVG Dewar with Pipette, PTFE stirrer, thermistor, readout panel with T / ΔT / time–temp curve, ambient C_eff, q_cal, ΔH_neut live panels |
| Tab 2: Strong vs Weak vs Bomb vs Titration | 4-card comparative panel with net-ionic equations and corrected enthalpies |
| Tab 3: Adiabatic Cooling Extrapolation & Heat Loss Audit | SVG thermogram with pre/rise/post curves + extrapolation lines; 5-point audit list (Regnault-Pfaundler, Dewar vacuum, PTFE lid, stirring friction, OLS insulation) |
| Notebook + OLS fit | Live SVG ΔT-vs-n scatter with least-squares fit (SI units); gradient → ΔH = −m·C_eff; CSV export; localStorage persistence; remove/clear |
| Method steps | Same six steps, collapsible "Why this step matters" |
| Quiz | Same 4 general-knowledge questions, inline feedback |
| CTA | Links back to `/labzones/chemistry` (catalogue with calorimetry as second live experiment) |
