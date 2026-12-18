import type { Metadata } from "next";
import Link from "next/link";
import ClientModelViewer from "@/components/labzones/ClientModelViewer";
import { Wordmark } from "@/components/landing/Header";
import ExperimentCatalogue, {
  type CatalogueItem,
} from "@/components/labzones/ExperimentCatalogue";
import LineExplorer from "@/components/math/LineExplorer";

export const metadata: Metadata = {
  title: "Mathematics Lab — PRITHVIX",
  description:
    "Walk into the PRITHVIX maths lab: geometry, algebra, graphs and patterns you can see, touch and orbit — prediction-first, visual and evidence-based.",
};

const MATH_EXPERIMENTS: CatalogueItem[] = [
  {
    name: "Bisection Method & Convergence",
    description:
      "Track a bracket halving around a real root of x³ − x − 2. Log the width each step, regress log₂Δx against k, and watch C = 0.5 fall out of exact IEEE 754 arithmetic.",
    status: "live",
    href: "/labzones/mathematics/bisection",
    level: "Grades 9–12 · Numerical methods",
    icon: "graph",
  },
  {
    name: "Line Explorer",
    description:
      "Drive m and b yourself and watch the equation y = mx + b redraw itself — slope, intercepts and angle, understood by feel.",
    status: "live",
    href: "#line-explorer",
    level: "Grades 8–11 · Algebra",
    icon: "graph",
  },
  {
    name: "Geometric Solids",
    description:
      "Orbit a glass prism and other solids — faces, edges, vertices and cross-sections, not just formulas.",
    status: "live",
    href: "#solids",
    level: "Grades 6–10 · Geometry",
    icon: "shapes",
  },
  {
    name: "Trigonometry Waves",
    description:
      "Sine and cosine drawn by a swinging radius arm — amplitude, frequency and phase on a live oscilloscope trace.",
    status: "soon",
    level: "Grades 10–12 · Trigonometry",
    icon: "wave",
  },
  {
    name: "Coordinate Geometry",
    description:
      "Distance, midpoint and gradient between two draggable points — measure the geometry yourself.",
    status: "soon",
    level: "Grades 8–10 · Geometry",
    icon: "ruler",
  },
  {
    name: "Probability Lab",
    description:
      "Flip hundreds of virtual coins, watch the law of large numbers take over, and compare with your prediction.",
    status: "soon",
    level: "Grades 7–10 · Probability",
    icon: "percent",
  },
  {
    name: "Systems of Equations",
    description:
      "Two lines hunting one intersection — graphical and algebraic solution, verified side by side.",
    status: "soon",
    level: "Grades 9–11 · Algebra",
    icon: "sigma",
  },
];

export default function MathPage() {
  return (
    <main className="subject-page subject-mathematics">
      <header className="lab-topbar">
        <Link className="lab-logo-pill" href="/" aria-label="PRITHVIX home">
          <Wordmark />
        </Link>
        <Link className="lab-topbar-back" href="/labzones">
          ← Lab Zones
        </Link>
      </header>

      <section
        className="subject-hero maths-hero"
        aria-label="Mathematics exploration environment"
      >
        <div className="subject-hero-inner">
          <span className="subject-pill">Zone 03 · Mathematics</span>
          <h1 className="subject-title">
            MATHEMATICS<br />
            <span className="accent">LAB</span>
          </h1>
          <p className="subject-sub">
            Geometry, algebra, graphs and patterns — mathematics you can see,
            touch and orbit, explored with the same evidence-first method as
            the rest of PRITHVIX.
          </p>
        </div>
        <div style={{ alignSelf: "center", justifySelf: "center", width: "100%", maxWidth: 380 }}>
          <ClientModelViewer file="atomic-orbitals.glb" height={260} />
        </div>
      </section>

      <section className="subject-section" id="experiments" aria-labelledby="math-catalogue">
        <div className="catalogue-head">
          <div>
            <h2 className="catalogue-title" id="math-catalogue">
              The experiments
            </h2>
            <p className="catalogue-sub">
              Three live explorers — more investigations are in development.
            </p>
          </div>
          <Link className="lab-btn" href="/labzones/mathematics/bisection">
            Start the bisection lab →
          </Link>
        </div>
        <ExperimentCatalogue items={MATH_EXPERIMENTS} />
      </section>

      <section className="subject-section" id="line-explorer" style={{ paddingTop: 0 }}>
        <LineExplorer />
      </section>

      <section className="subject-section" id="solids" style={{ paddingTop: 0 }}>
        <div className="lab-panel" style={{ borderColor: "rgba(192,132,252,0.35)" }}>
          <h3 className="lab-panel-title" style={{ color: "var(--subject)" }}>
            Geometric Solids — orbit them
          </h3>
          <p style={{ margin: "0 0 14px", color: "rgba(22,22,22,0.75)", fontSize: 14 }}>
            Drag to rotate. Count the faces, edges and vertices yourself.
          </p>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))", gap: 16 }}>
            <div style={{ borderRadius: 14, border: "1px solid rgba(22,22,22,0.12)", background: "#1b1230", overflow: "hidden" }}>
              <ClientModelViewer file="glass-prism.glb" height={220} />
              <p style={{ margin: "0 0 12px", textAlign: "center", color: "#f5f3ec", fontSize: 13 }}>
                Glass prism — refraction geometry
              </p>
            </div>
            <div style={{ borderRadius: 14, border: "1px solid rgba(22,22,22,0.12)", background: "#1b1230", overflow: "hidden" }}>
              <ClientModelViewer file="newtons-cradle.glb" height={220} />
              <p style={{ margin: "0 0 12px", textAlign: "center", color: "#f5f3ec", fontSize: 13 }}>
                Newton&apos;s cradle — conservation laws in motion
              </p>
            </div>
          </div>
        </div>
      </section>
    </main>
  );
}
