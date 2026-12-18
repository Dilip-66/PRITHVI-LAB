# Open STEM Lab — Bisection Method & Convergence: Forensic Inspection Report

**Reference:** https://www.openstemlab.org/mathematics/bisection-method-root-convergence/ (+ `/theory/`, `/report/`)
**Method:** Headless Chromium (Playwright) — live DOM, computed styles, interaction testing.
**Date:** 2026-11-18

## 1. Page inventory (top → bottom)

| # | Section | Content |
|---|---------|---------|
| 1 | Lesson sidebar | "openSTEMlab." / `Learn by computing. Understand by convergence.` / ← Mathematics labs / `LABORATORY 01` / nav (Explore, Understand the theory, Know your tools, Follow the method, Analyse your results, Check your understanding, Sample lab report, Search all experiments) / ← All subjects |
| 2 | Breadcrumb bar | `Mathematics / Bisection Method & Convergence` · `FREE TO EXPLORE` |
| 3 | Hero | Kicker `LABORATORY 01 · MATHEMATICS` · H1 "Root-Finding and Linear Error Convergence via the Bisection Method" · sub-copy · chips: Workbench / Detailed theory / Method / My results / Example report |
| 4 | Workbench | H2 "Your virtual mathematics laboratory." + orange "Reset parameters". Dark indigo panel (`rgb(11,15,25)`) with 3 tabs: 📐 Bisection Iteration & Interval Reduction / 📊 Bisection vs Regula Falsi vs Secant / ⚡ Bolzano's Theorem & Function Landscape. Caption: "Mathematical operations are computed deterministically using 64-bit IEEE 754 precision…" |
| 5 | Computational tools | H2 "Computational tools & numerical modules." + 6 cards (IEEE 754 Double-Precision Arithmetic Unit / Dynamic Continuous Function Evaluator & Sign Detector / Bisection Interval Halving Coordinate Register / Asymptotic Convergence Rate & Error Log Analyzer / Interactive Function Plotter & Root Bracketing Canvas / Verification Matrix & Cardano Analytical Reference Benchmark with x* ≈ 1.5213797) |
| 6 | Method | 6 steps (01 Verification of Bolzano's IVT / 02 First Midpoint Evaluation & Sign Determination (k = 1) / 03 Iterative Bisection across Steps k = 2 to k = 6 / 04 Tabulation of Bracketing Intervals & Error Bounds / 05 Logarithmic Linearization of Interval Widths / 06 OLS Regression & Convergence Rate Extraction: slope must be −1.00000, C = 2^m = 0.5000, 1 binary bit per iteration) |
| 7 | Notebook | `YOUR NOTEBOOK · N OBSERVATIONS` · H2 "Turn measurements into mathematical insight." · chart card (log2 Δx vs k scatter, axis titles `Iteration Step k` / `Base-2 Logarithm of Interval Width log2(Δx_k)`) · `LINEAR ASYMPTOTIC FIT · y = mx + b` — formula `log_2(Δx_k) = −1.000 · k + 0.000 ⟹ C = 2^{-1} = 0.500` · observations table (duplicated columns) · `↓ Export CSV` / `Clear notebook` · H3 "Calculate it yourself." with asymptotic error constant C estimate |
| 8 | Check your understanding | 4 MCQs with inline feedback (iteration count for [0,4] root error < 0.001 / order α = 1 C = 0.5 / why (x−3)² fails / c = a + (b−a)/2 preference) |
| 9 | Footer | openstemlab. · All mathematics labs · Deterministic numerical model |

**Companion pages:** `/theory/` — derivation of the method, Bolzano's theorem, convergence analysis; `/report/` — worked example with simulated iterations, table of (k, aₖ, bₖ, cₖ, Δxₖ), graph, regression (verified our build reproduces them: Δx₁…Δx₆ = 0.5, 0.25, 0.125, 0.0625, 0.03125, 0.015625, log₂ Δx = −1…−6, gradient −1.0000, C = 0.500).

## 2. Design system (same family, indigo accent)

`--paper #f7f6f0`, `--ink #23392f` (body), `--muted #748078`, `--line #dde1d7`, `--orange #bc4d2d` (reset/accent), `--cream #eeeee4`, `--green #285848`. Workbench panel is **dark indigo**: `rgb(11,15,25)` body / `rgb(3,7,18)` surround, selected tab `rgb(49,46,129)` (indigo-900) with `rgb(79,70,229)` (indigo-600) border and white text; telemetry panels `rgb(5,8,20)`; meta chips `rgb(238,242,255)` bg / `rgb(55,48,163)` text (indigo-50/800). Fonts: DM Sans + Manrope. H1 52px Manrope 700.

## 3. Workbench behaviour (verified)

- **Iteration Step k slider** 1–6, synced number input (default 1).
- **Interval Bracket Width Δxₖ** — computes Δxₖ for step k; status → "Computation finished; ready to record."
- **Record observation** — appends (k, Δxₖ, log₂Δxₖ) row; counter increments.
- **OLS regression on 6 steps** returns gradient m = −1.0000, intercept b = 0.0000, R² = 1.000000, "Asymptotic error constant C = 2^slope = 0.5000" — identical to the model's exact sequence.

## 4. Data model (deterministic, IEEE 754)

- f(x) = x³ − x − 2, continuous on [1, 2], f(1)·f(2) = −8 < 0 → root exists.
- Iteration: cₖ = (aₖ + bₖ)/2; keep the subinterval containing the sign change; Δxₖ = 1/2ᵏ.
- Root x* = (1 + √19/27)^(1/3) + (1 − √19/27)^(1/3) ≈ 1.5213797.
- log₂(Δxₖ) = −k exactly; LS recovers slope −1, C = 2^slope = 0.5 (linear convergence, one binary bit/step).

## 5. Assets & licensing

Not reused. Original SVG apparatus/plot; fonts via Google Fonts CDN.

## 6. PRITHVI LAB implementation mapping

| Reference element | PRITHVI LAB equivalent |
|---|---|
| Lesson sidebar nav | PRITHVI LAB top bar + kicker chips |
| Tab 1: Bisection Iteration & Interval Reduction | `BisectionLab.tsx` — dark-indigo workbench, animated SVG of f(x) with narrowing brackets [aₖ, bₖ] and midpoint markers, telemetry column (k, target C, mode) |
| Tab 2: Bisection vs Regula Falsi vs Secant | Comparison cards of convergence orders (Bisection α=1.0 C=0.5, Secant α≈1.618, Newton α=2, Halley α=3) with throughput factors |
| Tab 3: Bolzano's Theorem & Function Landscape | IVT condition visual, step-by-step sign-check, machine-epsilon and stability readout |
| Notebook + OLS fit | Live SVG log₂Δx-vs-k scatter with least-squares fit; gradient → C = 2^m; CSV export; localStorage persistence |
| Method steps | Same 6 steps + collapsible "Why this step matters" |
| Quiz | Same 4 questions, inline feedback |
| CTA | Links back to `/labzones/mathematics` (catalogue with bisection as live experiment) |
