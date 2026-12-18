# Open STEM Lab — Simple Pendulum: Forensic Inspection Report

**Reference:** https://www.openstemlab.org/physics/simple-pendulum/ (+ `/theory/`, `/report/`)
**Method:** Rendered-page inspection with headless Chromium (Playwright MCP) — live DOM, computed styles, interaction testing, viewport emulation. All values are direct observations unless marked *Inferred*.
**Date:** 2026-11-18

---

## 1. Page inventory (top → bottom)

| # | Section | Content |
|---|---------|---------|
| 1 | Lesson sidebar | "openSTEMlab." brand, `LEARN · EXPLORE · DISCOVER` tagline, ← Physics experiments, `EXPERIMENT 02`, nav: Explore the experiment / Understand the theory / Know your apparatus / Follow the method / Analyse your results / Check your understanding / Sample lab report / Search all experiments, bottom: `✳  Learn by doing. Understand by exploring.` + ← All subjects |
| 2 | Breadcrumb bar | `Physics / Simple pendulum` (left), `FREE TO EXPLORE` (right) |
| 3 | Hero | Kicker `EXPERIMENT 02 · PHYSICS LABORATORY`, H1 "Acceleration due to gravity with a simple pendulum" (Manrope 650, 52px, -2px), sub-copy (2 sentences), tab chips: Workbench / Detailed theory / Method / My results / Example report |
| 4 | Workbench | `CHANGE · OBSERVE · MEASURE` kicker, H2 "Your virtual workbench.", orange "Reset apparatus" text-button (top-right). Dark panel card with tablist (🔬 1. Apparatus Bench / ⚖️ 2. Multi-Sample Comparison / ⚛️ 3. Molecular / Dynamic Sandbox), dot-grid background, SVG pendulum apparatus, right control rail, status strip, footnote, collapsible "Simulation assumptions and limits" |
| 5 | Apparatus | H2 "Know your apparatus." + 4 cards (Bob and light string / Rigid support and clamp / Metre rule and angle guide / Timer and reference marker) with 1–2 sentence descriptions |
| 6 | Method | `FOLLOW THE METHOD` kicker, H2 "A reason behind every step.", intro re: objective + suggested lengths; 6 numbered steps (1 Define the length / 2 Set a small release / 3 Time 20 cycles / 4 Repeat and vary length / 5 Process observations / 6 Fit and interpret), each with body copy and a collapsible "Why this step matters" |
| 7 | Notebook | `YOUR NOTEBOOK · N OBSERVATIONS` kicker, H2 "Turn measurements into a result.", "See a complete example report ↗" link, left: chart card (SVG graph of T² vs L, title "Measured observations and fitted graph", axis labels `Length L (m)` / `Period squared T² (s²)`, caption "Points are your observations. The fit uses SI x and y values before display scaling."), right panel `LINEAR FIT · y = mx + b` with `T² = mL + b; g = 4π²/m` and empty-state guidance; below: observations table (# / Pendulum length L (m) / Time for 20 oscillations (s) / Length L (m) / Period squared T² (s²) / Remove) + empty state "No readings yet. Take a virtual measurement and record it."; buttons `↓ Export CSV`, `Clear notebook`; sub-section H3 "Calculate it yourself." with g-estimate input + "Check calculation" button |
| 8 | Check your understanding | `CHECK YOUR UNDERSTANDING` kicker, H2 "Explain what the measurements mean.", 3 MCQs with instant inline feedback statuses (e.g. "Correct. The period is proportional to the square root of length.") |
| 9 | Footer | `openstemlab.` / `All physics experiments` / `Ideal teaching model` |

**Companion pages**
- `/theory/` — same shell; H1 "Simple pendulum theory", sections 01–06 (period counting, restoring force / small-angle, effective length & mass independence, why 20 cycles, straight-line analysis, uncertainty), working equation `T² = mL + b; g = 4π²/m`, note: finite-amplitude correction T ≈ 2π√(L/g)[1 + θ₀²/16 + 11θ₀⁴/3072], angles >5° explorable but not recordable.
- `/report/` — "A worked simple pendulum lab report" (printable; 6 sections incl. Abstract with g = 9.7982 m s⁻², 0.086% from model; "Print / save as PDF" button; clearly labeled *simulated* observations).

---

## 2. Design system (measured)

### Colour tokens
| Token | Value | Use |
|---|---|---|
| `--paper` | `#f7f6f0` | page background (`rgb(247,246,240)`) |
| `--ink` | `#23392f` | primary text (`rgb(35,57,47)`) |
| `--muted` | `#748078` | secondary text (`rgb(116,128,120)`) |
| `--line` | `#dde1d7` | hairline borders/dividers |
| `--orange` | `#bc4d2d` | accent (reset, links, graph point, kicker text) `rgb(188,77,45)` |
| `--cream` | `#eeeee4` | sidebar background `rgb(238,238,229)` |
| `--green` | `#285848` | primary buttons (`rgb(40,88,72)`) |
| workbench panel | `≈#1f332b` dark green, dot-grid `rgba(255,255,255,0.05)` | apparatus card |
| dim text on dark | `rgb(200,211,201)` labels; `rgb(155,176,148)` inactive tabs | controls on dark panel |
| selected tab | bg `rgb(41,70,58)` / fg `rgb(242,250,236)` / border `rgb(72,108,92)` | tablist |
| bob | `#d6e2c4` | apparatus bob |
| panel radius | 4–5px (buttons), 8–10px (panels) | geometry |

### Typography
- Body: **DM Sans** 400/500/600/700. Headings: **Manrope** 400–800. Both via Google Fonts (`fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@400;500;600;700;800`).
- H1 52px / weight 650 / line-height 65px / letter-spacing −2px.
- H2 ~30px Manrope 700; H3 ~17–18px Manrope 650; kicker labels ~10–11px uppercase, letter-spaced, `--orange` or `--muted`.
- Body text 14–15px / DM Sans / line-height ≈ 1.65.

### Layout
- Sidebar 244px fixed, right edge `1px var(--line)`; content max-width ~1466px; header ~76px; two-column hero→workbench; workbench: `grid-template-columns: 1fr 320px` (canvas + control rail) inside a dark card; notebook split `1fr 320px`; cards 2-col apparatus (4) / 3-col method grid collapses on mobile.
- Breakpoints observed: ≥1280 desktop; 1024–1280 tighten widths; ≤1024 sidebar becomes horizontal scroll chip-nav (confirmed on 390×844 viewport); workbench/notebook stack; tabs wrap.

### Components (inventory)
Sidebar · brand lockup · breadcrumb bar · kicker · H1 display · tab chips (light, pill) · workbench card (dark, dot-grid bg) · tablist (dark) with emoji glyphs · primary/secondary/text buttons · sliders (`accent-color: rgb(71,113,87)`) · number inputs · spinbuttons · stat block (label + big value) · status strip (TIME FOR 20 OSCILLATIONS / MEASUREMENT STATUS) · SVG chart (axis titles, gridlines, orange point, no gridline labels other than ticks) · data table with remove link · empty states · collapsible "Why" · MCQ buttons with inline status · footnotes · "Simulation assumptions and limits" collapsible.

---

## 3. Workbench behaviour (verified)

- Slider **Pendulum length L** 0.35–1.0 m (default 0.60 m) with synced number input; **Starting amplitude** 1–45°, default 3°, warning "Use ≤5° …".
- **Pause motion** toggles swing animation; SVG pendulum swings with θ = θ₀·cos(√(g/L)·t).
- **Run a virtual timing** emits a model-generated timing for 20 oscillations (illustrative; 31.09 s observed at L=0.60 m) then enables **Record observation**.
- **Record observation** appends a row (L, t₂₀, T²); notebook count increments; graph shows one orange point (2.4165 s² @ 0.60 m observed).
- **Reset apparatus** returns length 0.60 m, amplitude 3°, clears standing measurement but **keeps notebook** (as observed).
- **Export CSV** / **Clear notebook** disabled until ≥1 reading; **Check calculation** verifies a student g estimate.
- Quiz: instant inline feedback on click (observed "Correct. The period is proportional to the square root of length.").

## 4. Notable defect in reference (do not replicate)
`physics-engine.js` throws `ReferenceError: isFieldMapping is not defined` on the **"3. Molecular / Dynamic Sandbox"** tab; the app silently renders the celestial-bodies content instead. Our implementation replaces tab 3 with a **working** phase-trace/energy view. `Tab 2` (Multi-Sample) renders Earth/Moon/Mars pendulums side-by-side (g = 9.807 / 1.625 / 3.721 m s⁻²) — retained, made interactive and correct.

## 5. Assets & licensing
- Site assets (style.css, physics-lesson.css, physics-engine.js, brand/*.svg) are **not reused** — incompatible licence, and the task forbids copying proprietary code. We re-implement components with original code and our own SVG.
- Google Fonts (DM Sans, Manrope) are CDN-linked and licence-free for web use.
- All copy for this document summarises purpose/structure; UI labels reproduced only where short and functional.

## 6. PRITHVI LAB implementation mapping

| Reference element | PRITHVI LAB equivalent |
|---|---|
| Paper/ink/orange/Manrope | New `--paper/--ink/--orange/--green…` tokens scoped to `.pendulum-lab` in `frontend/src/app/styles/pendulum-lab.css` (ours, not theirs) |
| Sidebar lesson nav | PRITHVI LAB top bar + kicker tab chips row (Workbench / Method / Results / Theory link / Quiz) |
| Workbench dark card | `PendulumWorkbench` component: tabbed apparatus (Apparatus Bench · Multi-Sample (Earth/Moon/Mars) · Dynamic Sandbox (displacement–time trace + energy bars)) |
| Virtual timing | Model-generated timing (labelled as such), elapsed → T, T² |
| Notebook + fit | `PendulumNotebook`: live SVG T²–L scatter with least-squares fit + g = 4π²/m readout, sortable rows, Export CSV, Clear, g-estimate checker; localStorage persistence; optional sync to a class attempt when a student group pass exists (`ADD trial` to backend) |
| Method steps | Same six steps + collapsibles |
| Quiz | Same 3 questions, inline feedback |
| CTA | Links back to `/labzones` and `/join` |

Backend integration: **no new backend endpoints**. When a student launches from a group workspace the page is embedded contextually; standalone `/labzones/physics/pendulum` works fully offline with localStorage notebook; when a group pass is present it syncs observations as trials through existing `/api/v1/experiments/.../trials` (authenticated group flow). All scientific computation stays in our engine/presentation layer (least-squares fit in component matches `scientific_engine/pendulum/comparison.py` semantics; not used for official grading).
