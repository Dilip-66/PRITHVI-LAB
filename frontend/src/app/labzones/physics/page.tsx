import type { Metadata } from "next";
import Link from "next/link";
import PhysicsHero from "@/components/labzones/PhysicsHero";
import ExperimentCatalogue, {
  type CatalogueItem,
} from "@/components/labzones/ExperimentCatalogue";
import { Wordmark } from "@/components/landing/Header";

export const metadata: Metadata = {
  title: "Physics Lab — PRITHVIX",
  description:
    "Walk into the PRITHVIX physics lab: orbit the benches, run the Simple Pendulum Investigation end to end — prediction, simulation, theory and real trials — with every result preserved.",
};

const PHYSICS_EXPERIMENTS: CatalogueItem[] = [
  {
    name: "Simple Pendulum Investigation",
    description:
      "Predict the period, measure real trials with a stopwatch and a retort stand, compare against theory, and get your evidence reviewed — fully wired to the PRITHVIX evidence engine.",
    status: "live",
    href: "/labzones/physics/pendulum",
    level: "Grades 8–11 · Mechanics",
    icon: "pendulum",
  },
  {
    name: "Vernier & Micrometer Metrology",
    description:
      "Read calipers and micrometers like a lab technician: least counts, zero errors, orthogonal diameter readings, ribbon circumferences and a π estimate from your own regression.",
    status: "live",
    href: "/labzones/physics/vernier",
    level: "Grades 8–11 · Measurement",
    icon: "ruler",
  },
  {
    name: "Simple Harmonic Motion",
    description:
      "Attach a mass to a spring and watch oscillation emerge. Measure amplitude, period and damping over repeated cycles.",
    status: "soon",
    level: "Grades 9–12 · Waves",
    icon: "wave",
  },
  {
    name: "Projectile Motion",
    description:
      "Launch angles, ranges and landing speeds. Predict the trajectory, then check the simulation against your trial data.",
    status: "soon",
    level: "Grades 9–11 · Mechanics",
    icon: "orbit",
  },
  {
    name: "Free Fall & Acceleration",
    description:
      "Drop objects over known heights and extract g from your own timestamps — theory vs measurement, always honest.",
    status: "soon",
    level: "Grades 8–10 · Mechanics",
    icon: "shapes",
  },
  {
    name: "Ohm's Law & Circuits",
    description:
      "Build series and parallel circuits, measure V and I, and watch the I–V line match your prediction.",
    status: "soon",
    level: "Grades 7–10 · Electricity",
    icon: "battery",
  },
  {
    name: "Lens Ray Diagram",
    description:
      "Trace rays through convex lenses, locate the focal point, and measure magnification with real optics.",
    status: "soon",
    level: "Grades 9–12 · Optics",
    icon: "prism",
  },
  {
    name: "Newton's Cradle",
    description:
      "Collisions, momentum transfer and energy losses — predict what happens with 2, 3 and 4 released balls.",
    status: "soon",
    level: "Grades 8–10 · Mechanics",
    icon: "magnet",
  },
];

export default function PhysicsPage() {
  return (
    <main className="subject-page subject-physics">
      <header className="lab-topbar" style={{ position: "absolute", top: 0, left: 0, right: 0 }}>
        <Link className="lab-logo-pill" href="/" aria-label="PRITHVIX home">
          <Wordmark />
        </Link>
        <Link className="lab-topbar-back" href="/labzones">
          ← Lab Zones
        </Link>
      </header>

      <section
        className="subject-hero"
        aria-label="3D physics laboratory"
        style={{ height: "clamp(430px, 56vh, 580px)" }}
      >
        <PhysicsHero />
        <div
          aria-hidden="true"
          style={{
            position: "absolute",
            inset: 0,
            background:
              "linear-gradient(90deg, rgba(247,246,240,0.96) 0%, rgba(247,246,240,0.74) 45%, rgba(247,246,240,0) 78%)",
            zIndex: 1,
          }}
        />
        <div className="subject-hero-inner" style={{ position: "absolute", top: 0, left: 0, right: 0, bottom: 0, padding: "40px", justifyContent: "flex-start" }}>
          <span className="subject-pill">Zone 01 · Physics</span>
          <h1 className="subject-title">
            PHYSICS<br />
            <span className="accent">LAB</span>
          </h1>
          <p className="subject-sub">
            Motion, forces, energy, light and electricity — explored with real
            instruments in a fully rendered 3D laboratory, backed by honest,
            immutable evidence.
          </p>
        </div>
      </section>

      <section className="subject-section" id="experiments" aria-labelledby="physics-catalogue">
        <div className="catalogue-head">
          <div>
            <h2 className="catalogue-title" id="physics-catalogue">
              The experiments
            </h2>
            <p className="catalogue-sub">
              Live and wired to the evidence engine — more are in development.
            </p>
          </div>
          <Link className="lab-btn" href="/labzones/physics/pendulum">
            Start the pendulum lab →
          </Link>
        </div>
        <ExperimentCatalogue items={PHYSICS_EXPERIMENTS} />
      </section>
    </main>
  );
}
